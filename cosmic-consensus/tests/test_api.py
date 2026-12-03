import base64
import json
import os
import time

import boto3
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from moto import mock_aws

REGION = "ap-south-1"
POOL = "ap-south-1_TESTPOOL"
CLIENT = "testclient123"
HOST = "abc123.lambda-url.ap-south-1.on.aws"
ISS = f"https://cognito-idp.{REGION}.amazonaws.com/{POOL}"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
JWK = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key()))
JWK.update(kid="k1", alg="RS256", use="sig")

PROFILE = {"birth_date": "1990-08-15", "birth_time": "06:30:00", "time_accuracy": "exact",
           "place": "New Delhi, India", "lat": 28.6139, "lon": 77.209, "zone": "Asia/Kolkata",
           "full_name": "Asha Kumari Verma", "confirmed_offset_minutes": 330}


def token(sub="user-a", **over):
    now = int(time.time())
    claims = {"sub": sub, "iss": ISS, "client_id": CLIENT, "token_use": "access", "iat": now,
              "exp": now + 3600, "auth_time": now, "username": sub}
    claims.update(over)
    return jwt.encode(claims, KEY, algorithm="RS256", headers={"kid": "k1"})


@pytest.fixture()
def app(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", REGION)
    monkeypatch.setenv("AWS_REGION", REGION)
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("COSMIC_LOCAL_CONFIG", "1")
    monkeypatch.setenv("COSMIC_SSM_PREFIX", "/cosmic")
    monkeypatch.setenv("COSMIC_TABLE", "cosmic-test")
    monkeypatch.setenv("COSMIC_USER_POOL_ID", POOL)
    monkeypatch.setenv("COSMIC_CLIENT_ID", CLIENT)
    monkeypatch.setenv("COSMIC_AUTH_DOMAIN", "https://cosmic.auth.ap-south-1.amazoncognito.com")
    monkeypatch.setenv("COSMIC_DATA_KEY", base64.b64encode(os.urandom(32)).decode())
    monkeypatch.setenv("COSMIC_READINGS_PER_DAY", "3")
    with mock_aws():
        boto3.client("dynamodb", region_name=REGION).create_table(
            TableName="cosmic-test", BillingMode="PROVISIONED",
            ProvisionedThroughput={"ReadCapacityUnits": 5, "WriteCapacityUnits": 5},
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"},
                                  {"AttributeName": "sk", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}])
        from cosmic.api import auth, config, handler
        config.load.cache_clear()
        handler._store = None
        monkeypatch.setattr(auth, "_jwks", lambda issuer: {"keys": [JWK]})
        deleted = []

        class FakeCognito:
            def admin_delete_user(self, **kw):
                deleted.append(kw)

        real_client = boto3.client
        monkeypatch.setattr(boto3, "client", lambda svc, **kw: FakeCognito() if svc == "cognito-idp" else real_client(svc, **kw))
        handler.deleted = deleted
        yield handler
        config.load.cache_clear()
        handler._store = None


def call(h, method, path, body=None, tok=None, origin=True, raw=None):
    headers = {"host": HOST}
    if tok:
        headers["authorization"] = f"Bearer {tok}"
    if origin and method != "GET":
        headers["origin"] = f"https://{HOST}"
    ev = {"rawPath": path, "requestContext": {"http": {"method": method}, "domainName": HOST},
          "headers": headers, "body": raw if raw is not None else (json.dumps(body) if body is not None else None)}
    r = h.lambda_handler(ev)
    body = r["body"]
    if r.get("isBase64Encoded"):
        return r, base64.b64decode(body)
    return r, json.loads(body)


def test_static_shell_and_security_headers(app):
    r, body = call(app, "GET", "/")
    assert r["statusCode"] == 200 and b"Cosmic Consensus" in body
    hdr = r["headers"]
    assert hdr["x-frame-options"] == "DENY"
    assert "max-age" in hdr["strict-transport-security"]
    assert "frame-ancestors 'none'" in hdr["content-security-policy"]
    assert "unsafe-inline" not in hdr["content-security-policy"]
    r, body = call(app, "GET", "/config.json")
    assert body["clientId"] == CLIENT
    r, _ = call(app, "GET", "/cities.json")
    assert r["headers"]["content-encoding"] == "gzip"


def test_api_requires_valid_token(app):
    assert call(app, "GET", "/api/profile")[0]["statusCode"] == 401
    assert call(app, "GET", "/api/profile", tok="garbage")[0]["statusCode"] == 401
    assert call(app, "GET", "/api/profile", tok=token(exp=int(time.time()) - 600))[0]["statusCode"] == 401
    assert call(app, "GET", "/api/profile", tok=token(client_id="other"))[0]["statusCode"] == 401
    assert call(app, "GET", "/api/profile", tok=token(token_use="id"))[0]["statusCode"] == 401
    other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    forged = jwt.encode({"sub": "x", "iss": ISS, "client_id": CLIENT, "token_use": "access",
                         "iat": int(time.time()), "exp": int(time.time()) + 60}, other_key,
                        algorithm="RS256", headers={"kid": "k1"})
    assert call(app, "GET", "/api/profile", tok=forged)[0]["statusCode"] == 401


def test_full_flow_and_isolation(app):
    a, b = token("user-a"), token("user-b")
    r, _ = call(app, "PUT", "/api/profile", PROFILE, tok=a)
    assert r["statusCode"] == 200
    r, p = call(app, "GET", "/api/profile", tok=a)
    assert p["version"] == 1 and p["zone"] == "Asia/Kolkata"
    assert call(app, "GET", "/api/profile", tok=b)[0]["statusCode"] == 404

    r, rd = call(app, "POST", "/api/readings", {}, tok=a)
    assert r["statusCode"] == 201, rd
    rid = rd["id"]
    assert len(rd["reading"]["consensus"]["domains"]) == 6
    r, lst = call(app, "GET", "/api/readings", tok=a)
    assert [x["id"] for x in lst["readings"]] == [rid]
    assert call(app, "GET", f"/api/readings/{rid}", tok=a)[0]["statusCode"] == 200
    assert call(app, "GET", f"/api/readings/{rid}", tok=b)[0]["statusCode"] == 404
    assert call(app, "GET", "/api/readings", tok=b)[1]["readings"] == []

    # Edit re-versions the profile
    call(app, "PUT", "/api/profile", {**PROFILE, "time_accuracy": "approx_15m"}, tok=a)
    r, ex = call(app, "GET", "/api/export", tok=a)
    assert ex["profile"]["version"] == 2 and len(ex["profile_history"]) == 2 and len(ex["readings"]) == 1

    # Data at rest is encrypted: no birth data in the raw item
    items = boto3.resource("dynamodb", region_name=REGION).Table("cosmic-test").scan()["Items"]
    raw = json.dumps(items, default=str)
    assert "1990-08-15" not in raw and "Asha" not in raw and "28.6139" not in raw

    r, d = call(app, "DELETE", "/api/account", tok=a)
    assert r["statusCode"] == 200 and d["account_deleted"]
    assert app.deleted and app.deleted[0]["Username"] == "user-a"
    assert call(app, "GET", "/api/profile", tok=a)[0]["statusCode"] == 404
    assert call(app, "GET", "/api/readings", tok=a)[1]["readings"] == []


def test_delete_requires_recent_sign_in(app):
    old = token("user-c", auth_time=int(time.time()) - 3600)
    r, body = call(app, "DELETE", "/api/account", tok=old)
    assert r["statusCode"] == 401 and body["detail"]["reauth"]


def test_rate_limit(app):
    a = token("user-r")
    call(app, "PUT", "/api/profile", PROFILE, tok=a)
    codes = [call(app, "POST", "/api/readings", {}, tok=a)[0]["statusCode"] for _ in range(4)]
    assert codes == [201, 201, 201, 429]


def test_validation(app):
    a = token()
    bad = [{**PROFILE, "lat": 91}, {**PROFILE, "zone": "Nowhere/City"}, {**PROFILE, "birth_date": "1700-01-01"},
           {**PROFILE, "full_name": "<script>"}, {**PROFILE, "user_id": "someone-else"}]
    for b in bad:
        assert call(app, "PUT", "/api/profile", b, tok=a)[0]["statusCode"] == 422, b
    r, body = call(app, "PUT", "/api/profile", {**PROFILE, "confirmed_offset_minutes": 0}, tok=a)
    assert r["statusCode"] == 409
    r, body = call(app, "POST", "/api/resolve-time",
                   {"birth_date": "2021-03-14", "birth_time": "02:30:00", "zone": "America/New_York"}, tok=a)
    assert r["statusCode"] == 422 and "did not exist" in body["error"]
    assert call(app, "PUT", "/api/profile", raw="{not json", tok=a)[0]["statusCode"] == 400
    assert call(app, "PUT", "/api/profile", raw="x" * 20000, tok=a)[0]["statusCode"] == 413


def test_cross_origin_refused(app):
    ev_tok = token()
    h = app
    ev = {"rawPath": "/api/readings", "requestContext": {"http": {"method": "POST"}, "domainName": HOST},
          "headers": {"host": HOST, "origin": "https://evil.example", "authorization": f"Bearer {ev_tok}"}, "body": "{}"}
    assert h.lambda_handler(ev)["statusCode"] == 403


def test_reading_before_profile(app):
    assert call(app, "POST", "/api/readings", {}, tok=token("new"))[0]["statusCode"] == 409


def test_logs_have_no_birth_data(app, caplog):
    import logging
    caplog.set_level(logging.INFO, logger="cosmic")
    call(app, "PUT", "/api/profile", PROFILE, tok=token("log"))
    text = caplog.text
    assert "1990" not in text and "Asha" not in text and "28.61" not in text
