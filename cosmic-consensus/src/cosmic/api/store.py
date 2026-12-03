"""DynamoDB access. Every key is prefixed with the caller's Cognito sub; no route accepts a
user id from the client. Birth data and readings are sealed with AES-256-GCM."""
from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from . import crypto


class RateLimited(Exception):
    pass


class Store:
    def __init__(self, table_name: str, key: bytes, region: str, resource=None):
        self.t = (resource or boto3.resource("dynamodb", region_name=region)).Table(table_name)
        self.key = key

    @staticmethod
    def pk(sub: str) -> str:
        return f"USER#{sub}"

    # ---- profile (re-versioned on every edit)
    def get_profile(self, sub: str) -> dict | None:
        it = self.t.get_item(Key={"pk": self.pk(sub), "sk": "PROFILE"}).get("Item")
        if not it:
            return None
        data = crypto.open_(self.key, sub, it["blob"])
        return {**data, "version": int(it["version"]), "updated_at": it["updated_at"]}

    def put_profile(self, sub: str, data: dict) -> int:
        now = _now()
        for _ in range(3):
            cur = self.t.get_item(Key={"pk": self.pk(sub), "sk": "PROFILE"}).get("Item")
            version = int(cur["version"]) + 1 if cur else 1
            blob = crypto.seal(self.key, sub, data)
            try:
                self.t.put_item(
                    Item={"pk": self.pk(sub), "sk": "PROFILE", "version": version, "blob": blob, "updated_at": now},
                    ConditionExpression="attribute_not_exists(pk) OR version = :v",
                    ExpressionAttributeValues={":v": version - 1},
                )
            except ClientError as exc:
                if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                    continue
                raise
            self.t.put_item(Item={"pk": self.pk(sub), "sk": f"PROFILEV#{version:06d}", "blob": blob,
                                  "updated_at": now})
            return version
        raise RuntimeError("profile update conflict, please retry")

    # ---- readings
    def put_reading(self, sub: str, profile_version: int, reading: dict) -> str:
        rid = uuid.uuid4().hex
        created = _now()
        self.t.put_item(Item={"pk": self.pk(sub), "sk": f"READING#{created}#{rid}", "id": rid,
                              "created_at": created, "profile_version": profile_version,
                              "summary": _summary(reading),
                              "blob": crypto.seal(self.key, sub, reading)})
        return rid

    def list_readings(self, sub: str) -> list[dict]:
        items = self._query(sub, "READING#", project="id, created_at, profile_version, summary")
        items.sort(key=lambda x: x["created_at"], reverse=True)
        return [{"id": i["id"], "created_at": i["created_at"], "profile_version": int(i["profile_version"]),
                 "summary": i.get("summary", {})} for i in items]

    def get_reading(self, sub: str, rid: str) -> dict | None:
        for it in self._query(sub, "READING#"):
            if it["id"] == rid:
                return {"id": rid, "created_at": it["created_at"],
                        "profile_version": int(it["profile_version"]),
                        "reading": crypto.open_(self.key, sub, it["blob"])}
        return None

    # ---- rate limits: one counter item per user/kind/day, expired by TTL
    def hit(self, sub: str, kind: str, limit: int) -> int:
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        try:
            r = self.t.update_item(
                Key={"pk": self.pk(sub), "sk": f"RATE#{kind}#{day}"},
                UpdateExpression="ADD #c :one SET #ttl = :ttl",
                ConditionExpression="attribute_not_exists(#c) OR #c < :lim",
                ExpressionAttributeNames={"#c": "count", "#ttl": "ttl"},
                ExpressionAttributeValues={":one": 1, ":lim": limit, ":ttl": int(time.time()) + 2 * 86400},
                ReturnValues="UPDATED_NEW")
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise RateLimited(kind) from exc
            raise
        return int(r["Attributes"]["count"])

    # ---- export and delete
    def export(self, sub: str) -> dict:
        items = self._query(sub, "")
        out = {"profile": None, "profile_history": [], "readings": []}
        for it in items:
            sk = it["sk"]
            if sk == "PROFILE":
                out["profile"] = {**crypto.open_(self.key, sub, it["blob"]), "version": int(it["version"])}
            elif sk.startswith("PROFILEV#"):
                out["profile_history"].append({"version": int(sk.split("#")[1]), "updated_at": it["updated_at"],
                                               **crypto.open_(self.key, sub, it["blob"])})
            elif sk.startswith("READING#"):
                out["readings"].append({"id": it["id"], "created_at": it["created_at"],
                                        "profile_version": int(it["profile_version"]),
                                        "reading": crypto.open_(self.key, sub, it["blob"])})
        return out

    def delete_all(self, sub: str) -> int:
        items = self._query(sub, "", project="pk, sk")
        with self.t.batch_writer() as bw:
            for it in items:
                bw.delete_item(Key={"pk": it["pk"], "sk": it["sk"]})
        return len(items)

    def _query(self, sub: str, prefix: str, project: str | None = None) -> list[dict]:
        cond = Key("pk").eq(self.pk(sub))
        if prefix:
            cond = cond & Key("sk").begins_with(prefix)
        kw = {"KeyConditionExpression": cond}
        if project:
            names = {f"#a{i}": a.strip() for i, a in enumerate(project.split(","))}
            kw["ProjectionExpression"] = ", ".join(names)
            kw["ExpressionAttributeNames"] = names
        out, start = [], None
        while True:
            if start:
                kw["ExclusiveStartKey"] = start
            r = self.t.query(**kw)
            out.extend(r["Items"])
            start = r.get("LastEvaluatedKey")
            if not start:
                return out


def _summary(reading: dict) -> dict:
    """Non-sensitive counts shown in History without decrypting each reading."""
    return {d["domain"]: len(d["predictions"]) for d in reading["consensus"]["domains"]}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")
