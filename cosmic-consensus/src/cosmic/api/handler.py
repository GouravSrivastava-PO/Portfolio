"""Lambda Function URL entry point: serves the static frontend and the JSON API.

Logs record route, status and duration only. They never contain birth data or tokens.
"""
from __future__ import annotations

import base64
import gzip
import json
import logging
import mimetypes
import os
import re
import time
from datetime import datetime, timezone
from functools import lru_cache

from pydantic import ValidationError

from .. import reading as reading_mod
from ..core.context import Birth, Settings
from ..core.timeutil import BirthTimeError, resolve_local_time
from . import auth, config, schemas
from .store import RateLimited, Store

log = logging.getLogger("cosmic")
log.setLevel(logging.INFO)

STATIC_DIR = os.environ.get("COSMIC_STATIC_DIR",
                            os.path.join(os.path.dirname(__file__), "..", "..", "..", "frontend"))
STATIC_FILES = {"/": "index.html", "/index.html": "index.html", "/app.js": "app.js",
                "/app.css": "app.css", "/cities.json": "cities.json.gz", "/favicon.svg": "favicon.svg",
                "/LICENSE.txt": "LICENSE.txt"}
REAUTH_SECONDS = 300
READING_ID = re.compile(r"^[0-9a-f]{32}$")
_store: Store | None = None


class HttpError(Exception):
    def __init__(self, status: int, message: str, detail=None):
        super().__init__(message)
        self.status, self.message, self.detail = status, message, detail


def store() -> Store:
    global _store
    if _store is None:
        c = config.load()
        _store = Store(c.table, c.data_key, c.region)
    return _store


# ------------------------------------------------------------------ security headers

def _csp(cfg: config.Config | None) -> str:
    auth_origin = cfg.auth_domain if cfg else ""
    idp = f"https://cognito-idp.{cfg.region}.amazonaws.com" if cfg else ""
    return ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
            f"connect-src 'self' {auth_origin} {idp}; font-src 'self'; manifest-src 'self'; "
            f"form-action 'self' {auth_origin}; frame-ancestors 'none'; base-uri 'none'")


def _headers(content_type: str, cfg=None, extra: dict | None = None) -> dict:
    h = {"content-type": content_type,
         "strict-transport-security": "max-age=63072000; includeSubDomains",
         "x-frame-options": "DENY", "x-content-type-options": "nosniff",
         "referrer-policy": "no-referrer",
         "permissions-policy": "geolocation=(), camera=(), microphone=(), payment=()",
         "cross-origin-opener-policy": "same-origin",
         "content-security-policy": _csp(cfg)}
    h.update(extra or {})
    return h


def _json(status: int, body, cfg=None) -> dict:
    return {"statusCode": status, "headers": _headers("application/json; charset=utf-8", cfg,
                                                      {"cache-control": "no-store"}),
            "body": json.dumps(body, ensure_ascii=False, default=str)}


# ------------------------------------------------------------------ static

@lru_cache(maxsize=16)
def _static(name: str) -> tuple[bytes, str, bool]:
    path = os.path.join(STATIC_DIR, name)
    with open(path, "rb") as fh:
        data = fh.read()
    if name.endswith(".gz"):
        return data, "application/json", True
    ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
    if ctype.startswith("text/") or ctype in ("application/javascript",):
        ctype += "; charset=utf-8"
    return data, ctype, False


def _serve_static(path: str, cfg) -> dict:
    if path == "/config.json":
        if cfg is None:
            raise HttpError(503, "not configured")
        body = {"region": cfg.region, "userPoolId": cfg.user_pool_id, "clientId": cfg.client_id,
                "authDomain": cfg.auth_domain}
        return {"statusCode": 200, "headers": _headers("application/json", cfg, {"cache-control": "no-cache"}),
                "body": json.dumps(body)}
    data, ctype, gz = _static(STATIC_FILES[path])
    extra = {"cache-control": "no-cache" if path in ("/", "/index.html") else "public, max-age=3600"}
    if gz:
        extra["content-encoding"] = "gzip"
    return {"statusCode": 200, "headers": _headers(ctype, cfg, extra),
            "body": base64.b64encode(data).decode(), "isBase64Encoded": True}


# ------------------------------------------------------------------ helpers

def _body(event) -> dict:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode()
    if len(raw) > 16_384:
        raise HttpError(413, "request too large")
    try:
        return json.loads(raw) if raw else {}
    except json.JSONDecodeError as exc:
        raise HttpError(400, "invalid JSON") from exc


def _caller(event, cfg) -> auth.Caller:
    h = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    authz = h.get("authorization", "")
    if not authz.lower().startswith("bearer "):
        raise HttpError(401, "sign-in required")
    try:
        return auth.verify(authz[7:].strip(), region=cfg.region, user_pool_id=cfg.user_pool_id,
                           client_id=cfg.client_id)
    except auth.AuthError as exc:
        raise HttpError(401, "sign-in required") from exc


def _same_origin(event) -> None:
    """Reject cross-site API calls; browsers always send Origin on POST/PUT/DELETE."""
    h = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    origin = h.get("origin")
    host = h.get("host") or event.get("requestContext", {}).get("domainName")
    if origin and origin != f"https://{host}":
        raise HttpError(403, "cross-origin request refused")


def _validation(exc: ValidationError) -> HttpError:
    detail = [{"field": ".".join(str(p) for p in e["loc"]), "message": e["msg"]} for e in exc.errors()]
    return HttpError(422, "invalid input", detail)


def _birth_from_profile(p: dict) -> Birth:
    rt = resolve_local_time(datetime.fromisoformat(p["birth_date"]).date(),
                            datetime.strptime(p["birth_time"], "%H:%M:%S").time(), p["zone"])
    return Birth(rt, p["lat"], p["lon"], p["place"], p.get("full_name"), p.get("time_accuracy", "exact"))


# ------------------------------------------------------------------ API routes

def route(method: str, path: str, event, cfg) -> dict:
    if method in ("POST", "PUT", "DELETE"):
        _same_origin(event)
    caller = _caller(event, cfg)
    st = store()
    sub = caller.sub

    if path == "/api/resolve-time" and method == "POST":
        try:
            body = schemas.ResolveIn(**_body(event))
            rt = resolve_local_time(body.birth_date, body.birth_time, body.zone)
        except ValidationError as exc:
            raise _validation(exc) from exc
        except BirthTimeError as exc:
            raise HttpError(422, str(exc)) from exc
        return _json(200, {"utc": rt.utc.isoformat(), "utc_offset_minutes": rt.utc_offset_minutes,
                           "zone_abbrev": rt.zone_abbrev, "zone": rt.zone}, cfg)

    if path == "/api/profile":
        if method == "GET":
            p = st.get_profile(sub)
            return _json(200 if p else 404, p or {"error": "no profile yet"}, cfg)
        if method == "PUT":
            try:
                body = schemas.ProfileIn(**_body(event))
                rt = resolve_local_time(body.birth_date, body.birth_time, body.zone)
            except ValidationError as exc:
                raise _validation(exc) from exc
            except BirthTimeError as exc:
                raise HttpError(422, str(exc)) from exc
            if rt.utc_offset_minutes != body.confirmed_offset_minutes:
                raise HttpError(409, "The UTC offset you confirmed no longer matches; please re-check.",
                                {"utc_offset_minutes": rt.utc_offset_minutes})
            try:
                st.hit(sub, "profile", cfg.profile_edits_per_day)
            except RateLimited as exc:
                raise HttpError(429, f"Profile can be edited {cfg.profile_edits_per_day} times a day.") from exc
            data = body.model_dump(mode="json", exclude={"confirmed_offset_minutes"})
            data["utc"] = rt.utc.isoformat()
            data["utc_offset_minutes"] = rt.utc_offset_minutes
            version = st.put_profile(sub, data)
            return _json(200, {**data, "version": version}, cfg)

    if path == "/api/readings":
        if method == "POST":
            try:
                body = schemas.ReadingIn(**_body(event))
            except ValidationError as exc:
                raise _validation(exc) from exc
            p = st.get_profile(sub)
            if not p:
                raise HttpError(409, "Create your birth profile first.")
            try:
                st.hit(sub, "reading", cfg.readings_per_day)
            except RateLimited as exc:
                raise HttpError(429, f"Limit of {cfg.readings_per_day} readings a day reached.") from exc
            settings = Settings(consensus_mode=body.consensus_mode, horizon_months=body.horizon_months)
            reading = reading_mod.generate(_birth_from_profile(p), settings)
            reading["profile_version"] = p["version"]
            rid = st.put_reading(sub, p["version"], reading)
            return _json(201, {"id": rid, "reading": reading}, cfg)
        if method == "GET":
            return _json(200, {"readings": st.list_readings(sub)}, cfg)

    m = re.fullmatch(r"/api/readings/([^/]+)", path)
    if m and method == "GET":
        rid = m.group(1)
        if not READING_ID.match(rid):
            raise HttpError(404, "not found")
        r = st.get_reading(sub, rid)
        if not r:
            raise HttpError(404, "not found")
        return _json(200, r, cfg)

    if path == "/api/export" and method == "GET":
        data = st.export(sub)
        data["exported_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        resp = _json(200, data, cfg)
        resp["headers"]["content-disposition"] = 'attachment; filename="cosmic-consensus-export.json"'
        return resp

    if path == "/api/account" and method == "DELETE":
        if time.time() - caller.auth_time > REAUTH_SECONDS:
            raise HttpError(401, "Please sign in again to confirm deletion.", {"reauth": True})
        n = st.delete_all(sub)
        import boto3
        boto3.client("cognito-idp", region_name=cfg.region).admin_delete_user(
            UserPoolId=cfg.user_pool_id, Username=caller.username)
        return _json(200, {"deleted_items": n, "account_deleted": True}, cfg)

    raise HttpError(404, "not found")


def lambda_handler(event, context=None):
    t0 = time.perf_counter()
    http = event.get("requestContext", {}).get("http", {})
    method = http.get("method", "GET").upper()
    path = event.get("rawPath") or "/"
    status = 500
    cfg = None
    try:
        try:
            cfg = config.load()
        except Exception:  # noqa: BLE001 - static shell still works without config
            log.exception("config load failed")
            if path.startswith("/api/"):
                raise HttpError(503, "service not configured")
        if method == "GET" and (path in STATIC_FILES or path == "/config.json"):
            resp = _serve_static(path, cfg)
        elif path.startswith("/api/"):
            resp = route(method, path, event, cfg)
        elif method == "GET" and "." not in path.rsplit("/", 1)[-1]:
            resp = _serve_static("/", cfg)   # client-side routes
        else:
            raise HttpError(404, "not found")
    except HttpError as exc:
        body = {"error": exc.message}
        if exc.detail is not None:
            body["detail"] = exc.detail
        resp = _json(exc.status, body, cfg)
    except Exception:  # noqa: BLE001
        log.exception("unhandled error on %s %s", method, path)
        resp = _json(500, {"error": "internal error"}, cfg)
    status = resp["statusCode"]
    log.info(json.dumps({"method": method, "path": re.sub(r"[0-9a-f]{32}", "{id}", path),
                         "status": status, "ms": round((time.perf_counter() - t0) * 1000)}))
    return resp
