# Admin guide

All commands assume `REGION=ap-south-1` and your personal AWS credentials. Run `scripts/inspect_account.sh` first whenever you're unsure which account you're signed in to.

## First deploy checklist

1. `terraform apply` (see README).
2. Invite yourself: `terraform output -raw invite_command`, then replace `YOUR_EMAIL`.
3. **Concurrency quota.** The apply files a free Service Quotas request (10 → 1,000 concurrent executions). Check it:
   `terraform output concurrency_quota_request_status` or `aws lambda get-account-settings --query AccountLimit.ConcurrentExecutions`.
   Once the limit shows 1000, set `reserved_concurrency = 2` in `infra/terraform.tfvars` and `terraform apply` again. Until then the function has no hard cap; your existing USD 1 and USD 5 budgets still alert.
4. Never publish the app URL. The Function URL is public, and unauthenticated requests still cost compute (see below).

## Cost ceiling and kill switch

Expected cost is ₹0: everything sits in always-free allowances (Lambda 1M requests / 400,000 GB-s, DynamoDB 25 RCU/WCU/25 GB, Cognito 10,000 MAU, SSM standard parameters, CloudWatch Logs 5 GB with 7-day retention).

Limits: reserved concurrency 2 (after step 3), 10-second timeout, Cognito sign-in on every API route, 30 readings and 5 profile edits per user per day.

Worst case with the cap on: a sustained flood against the public URL could keep 2 instances busy, roughly USD 50/month. If a budget alert fires:

```bash
aws lambda put-function-concurrency --region ap-south-1 --function-name cosmic-consensus --reserved-concurrent-executions 0
```

This stops all traffic immediately. To undo it, set the reserved concurrency back to 2: `terraform apply`, or the same command with `2`.

## Monthly check (5 minutes)

- `scripts/inspect_account.sh`: Free Tier forecasts should be well under the limits, and budget spend should be 0.
- Billing console → Free Tier page: confirm there are no "exceeds" warnings. AWS can change allowances (it changed SES in July 2026).
- Your Free account plan ends around **6 Apr 2027**. Upgrade to the Paid plan before then or the account is suspended; always-free allowances continue on Paid.

## Users

- Invite: `aws cognito-idp admin-create-user --region ap-south-1 --user-pool-id <pool> --username <email> --user-attributes Name=email,Value=<email> Name=email_verified,Value=true --desired-delivery-mediums EMAIL`
- Remove: users can delete themselves in the app (Birth Profile → Your data). As admin: `aws cognito-idp admin-delete-user ...`, plus delete their `USER#<sub>` items.
- Cognito's built-in email sender allows 50 emails a day, which is plenty for invites.

## Rotate the data-encryption key

```bash
aws lambda put-function-concurrency --region ap-south-1 --function-name cosmic-consensus --reserved-concurrent-executions 0
python scripts/rotate_data_key.py
aws lambda update-function-configuration --region ap-south-1 --function-name cosmic-consensus --description "key rotated $(date -u +%F)"
aws lambda put-function-concurrency --region ap-south-1 --function-name cosmic-consensus --reserved-concurrent-executions 2
```

The script decrypts everything with the old key before it writes anything. Terraform ignores later changes to the key's value.

## Deploy a new version / roll back

- New version: `python scripts/build_lambda.py && cd infra && terraform apply`.
- Roll back: check out the previous commit, rebuild, apply.
- Remove everything: export your data in the app first, set `deletion_protection = false` in `terraform.tfvars`, apply, then `terraform destroy`.

## Logs

CloudWatch log group `/aws/lambda/cosmic-consensus` (7 days). Lines contain method, path (reading ids masked), status and duration only, never birth data or tokens.

## About the pyswisseph wheel in vendor/

PyPI has no Python 3.12 Linux build of pyswisseph 2.10.3.2, so `vendor/` holds one built from the PyPI source in a `python:3.12-bullseye` container (glibc 2.31; it needs only GLIBC_2.29 symbols, and Lambda's Amazon Linux 2023 has 2.34). To rebuild it:
`docker run --rm -v $PWD/vendor:/out python:3.12-bullseye pip wheel --no-deps pyswisseph==2.10.3.2 -w /out`.
