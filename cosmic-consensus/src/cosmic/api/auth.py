"""Verifies Cognito access tokens: signature (JWKS), issuer, client, token_use and expiry."""
from __future__ import annotations

import json
import time
import urllib.request
from dataclasses import dataclass

import jwt

_JWKS: dict[str, tuple[float, dict]] = {}
JWKS_TTL = 3600


class AuthError(Exception):
    pass


@dataclass(frozen=True)
class Caller:
    sub: str
    auth_time: int
    username: str


def _jwks(issuer: str) -> dict:
    cached = _JWKS.get(issuer)
    if cached and time.time() - cached[0] < JWKS_TTL:
        return cached[1]
    with urllib.request.urlopen(f"{issuer}/.well-known/jwks.json", timeout=3) as r:
        keys = json.load(r)
    _JWKS[issuer] = (time.time(), keys)
    return keys


def verify(token: str, *, region: str, user_pool_id: str, client_id: str, jwks: dict | None = None) -> Caller:
    issuer = f"https://cognito-idp.{region}.amazonaws.com/{user_pool_id}"
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        raise AuthError("malformed token") from exc
    keys = (jwks or _jwks(issuer))["keys"]
    match = next((k for k in keys if k.get("kid") == header.get("kid")), None)
    if match is None:
        if jwks is None:
            _JWKS.pop(issuer, None)  # keys may have rotated; refetch once next time
        raise AuthError("unknown signing key")
    key = jwt.PyJWK(match).key
    try:
        claims = jwt.decode(token, key, algorithms=["RS256"], issuer=issuer,
                            options={"require": ["exp", "iat", "sub", "token_use"], "verify_aud": False},
                            leeway=30)
    except jwt.PyJWTError as exc:
        raise AuthError(str(exc)) from exc
    if claims.get("token_use") != "access":
        raise AuthError("not an access token")
    if claims.get("client_id") != client_id:
        raise AuthError("wrong client")
    return Caller(sub=claims["sub"], auth_time=int(claims.get("auth_time", 0)),
                  username=claims.get("username", ""))
