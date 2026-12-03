"""Re-encrypts every profile and reading with a new data key, then stores the new key in SSM.

Run from your own machine with the deploy credentials:  python scripts/rotate_data_key.py
Set the function's reserved concurrency to 0 first (kill switch) so nothing writes meanwhile.
"""
import base64
import os
import sys

import boto3

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from cosmic.api import crypto  # noqa: E402

REGION = os.environ.get("REGION", "ap-south-1")
NAME = os.environ.get("APP_NAME", "cosmic-consensus")
PARAM = f"/{NAME}/data_key"

ssm = boto3.client("ssm", region_name=REGION)
table = boto3.resource("dynamodb", region_name=REGION).Table(NAME)
old = base64.b64decode(ssm.get_parameter(Name=PARAM, WithDecryption=True)["Parameter"]["Value"])
new = os.urandom(32)

items, start = [], None
while True:
    kw = {"ExclusiveStartKey": start} if start else {}
    r = table.scan(**kw)
    items += [i for i in r["Items"] if "blob" in i]
    start = r.get("LastEvaluatedKey")
    if not start:
        break
# Decrypt everything first, so a bad key aborts before anything is written.
plain = [(i, crypto.open_(old, i["pk"][5:], i["blob"])) for i in items]
for item, data in plain:
    table.update_item(Key={"pk": item["pk"], "sk": item["sk"]}, UpdateExpression="SET blob = :b",
                      ExpressionAttributeValues={":b": crypto.seal(new, item["pk"][5:], data)})
ssm.put_parameter(Name=PARAM, Value=base64.b64encode(new).decode(), Type="SecureString", Overwrite=True)
print(f"Re-encrypted {len(plain)} items. Now force new Lambda containers (e.g. update the function) "
      "and remove the kill switch.")
