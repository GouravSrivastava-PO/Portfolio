"""Runtime configuration. Non-secret values come from environment variables set by Terraform;
the Cognito ids and the data key come from SSM Parameter Store (read once per container)."""
from __future__ import annotations

import base64
import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Config:
    region: str
    table: str
    user_pool_id: str
    client_id: str
    auth_domain: str          # e.g. https://cosmic-xyz.auth.ap-south-1.amazoncognito.com
    data_key: bytes           # 32 bytes for AES-256-GCM
    readings_per_day: int
    profile_edits_per_day: int


@lru_cache(maxsize=1)
def load() -> Config:
    region = os.environ.get("AWS_REGION", "ap-south-1")
    prefix = os.environ["COSMIC_SSM_PREFIX"]               # e.g. /cosmic-consensus
    if os.environ.get("COSMIC_LOCAL_CONFIG") == "1":       # tests and local runs
        params = {
            "user_pool_id": os.environ["COSMIC_USER_POOL_ID"],
            "client_id": os.environ["COSMIC_CLIENT_ID"],
            "auth_domain": os.environ["COSMIC_AUTH_DOMAIN"],
            "data_key": os.environ["COSMIC_DATA_KEY"],
        }
    else:
        import boto3
        ssm = boto3.client("ssm", region_name=region)
        names = [f"{prefix}/{k}" for k in ("user_pool_id", "client_id", "auth_domain", "data_key")]
        resp = ssm.get_parameters(Names=names, WithDecryption=True)
        if resp.get("InvalidParameters"):
            raise RuntimeError(f"missing SSM parameters: {resp['InvalidParameters']}")
        params = {p["Name"].rsplit("/", 1)[1]: p["Value"] for p in resp["Parameters"]}
    key = base64.b64decode(params["data_key"])
    if len(key) != 32:
        raise RuntimeError("data_key must be 32 bytes, base64-encoded")
    return Config(region=region, table=os.environ["COSMIC_TABLE"],
                  user_pool_id=params["user_pool_id"], client_id=params["client_id"],
                  auth_domain=params["auth_domain"].rstrip("/"), data_key=key,
                  readings_per_day=int(os.environ.get("COSMIC_READINGS_PER_DAY", "30")),
                  profile_edits_per_day=int(os.environ.get("COSMIC_PROFILE_EDITS_PER_DAY", "5")))
