"""Local preview with an in-memory DynamoDB (moto) and a fake sign-in. NEVER deploy this.

Usage: python scripts/dev_server.py  ->  http://localhost:8765  (token: "dev-token")
"""
import base64
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
os.environ.update({"AWS_DEFAULT_REGION": "ap-south-1", "AWS_REGION": "ap-south-1",
                   "AWS_ACCESS_KEY_ID": "dev", "AWS_SECRET_ACCESS_KEY": "dev",
                   "COSMIC_LOCAL_CONFIG": "1", "COSMIC_SSM_PREFIX": "/dev", "COSMIC_TABLE": "dev",
                   "COSMIC_USER_POOL_ID": "dev", "COSMIC_CLIENT_ID": "dev",
                   "COSMIC_AUTH_DOMAIN": "http://localhost:8765/fake-auth",
                   "COSMIC_DATA_KEY": base64.b64encode(os.urandom(32)).decode()})

from moto import mock_aws  # noqa: E402

mock = mock_aws()
mock.start()
import boto3  # noqa: E402

boto3.client("dynamodb").create_table(
    TableName="dev", BillingMode="PROVISIONED", ProvisionedThroughput={"ReadCapacityUnits": 5, "WriteCapacityUnits": 5},
    AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}],
    KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}])

from cosmic.api import auth, handler  # noqa: E402


def fake_verify(token, **_):
    if token != "dev-token":
        raise auth.AuthError("bad dev token")
    import time
    return auth.Caller(sub="dev-user", auth_time=int(time.time()), username="dev-user")


auth.verify = fake_verify
handler._same_origin = lambda event: None


class H(BaseHTTPRequestHandler):
    def _go(self):
        n = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(n).decode() if n else None
        ev = {"rawPath": self.path.split("?")[0], "requestContext": {"http": {"method": self.command}},
              "headers": dict(self.headers), "body": body}
        r = handler.lambda_handler(ev)
        data = base64.b64decode(r["body"]) if r.get("isBase64Encoded") else r["body"].encode()
        self.send_response(r["statusCode"])
        for k, v in r["headers"].items():
            if k not in ("strict-transport-security",):
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_PUT = do_DELETE = _go

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("http://localhost:8765")
    ThreadingHTTPServer(("127.0.0.1", 8765), H).serve_forever()
