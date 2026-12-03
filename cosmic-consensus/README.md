# Cosmic Consensus

> Self-contained module in this portfolio repository. Run every command below from this `cosmic-consensus/` folder; nothing here depends on the rest of the repo.

A personal web app that calculates Vedic, KP, Western and Numerology readings **independently** and shows a prediction only when every applicable system agrees on the same domain, direction and time window. Otherwise it says **"No common prediction found"** and explains why.

- No LLM anywhere: positions come from the Swiss Ephemeris, interpretations from versioned rule files (`src/cosmic/modules/*/rules.yaml`), each rule citing its source.
- Runs on AWS always-free allowances: one Python Lambda behind a free Function URL serves the frontend and the API; DynamoDB (provisioned 5/5), Cognito (Essentials) and SSM Parameter Store. No S3, CloudFront or API Gateway.
- Birth data is encrypted twice at rest, readable only by its owner, exportable and deletable.

Readings apply traditional astrological rules. They are interpretations, not verified forecasts, and not medical, legal or financial advice.

## Deploy (about 10 minutes)

You need Python 3.12+, Terraform 1.6+ and the AWS CLI, signed in to your **personal** AWS account with an IAM user or SSO role that has MFA (never root).

```bash
./scripts/inspect_account.sh            # confirms which account you're in; read-only
python scripts/build_lambda.py          # builds dist/lambda.zip (about 12 MB)
cd infra
terraform init
terraform plan -out=tfplan              # read it: about 20 resources, all in ap-south-1
terraform apply tfplan
```

Then invite yourself (Terraform prints this command with the pool id filled in):

```bash
terraform output -raw invite_command    # replace YOUR_EMAIL, then run it
```

Open `terraform output -raw app_url`, sign in with the temporary password from the email, and set your own password (you can add a passkey on the sign-in page).

After that, follow **docs/admin-guide.md**: turn on the reserved-concurrency cost cap once the quota request is approved, and do the monthly Free Tier check.

## Develop

```bash
docker build -f scripts/dev.Dockerfile -t cc-dev .   # Python 3.12 + deps (needs vendor/ wheel)
docker run --rm -v $PWD:/app cc-dev python -m pytest -q
docker run --rm --network host -v $PWD:/app cc-dev python scripts/dev_server.py   # http://localhost:8765
```

The local preview uses an in-memory DynamoDB and a fake sign-in. In the browser console run
`sessionStorage.setItem('tok', JSON.stringify({access:'dev-token', exp: Date.now()+3.6e6}))`, then reload.
(Build the image from a directory containing `vendor/`, `requirements*.txt` and, behind a TLS-inspecting proxy, its CA as `ca.crt`.)

## Layout

```
src/cosmic/core/          ephemeris wrapper, time zones, zodiac, Vimshottari, transit search, signal type
src/cosmic/modules/       vedic/ kp/ western/ numerology/  each: compute.py + rules.yaml (no module imports another)
src/cosmic/consensus/     agreement engine
src/cosmic/api/           Lambda handler, Cognito JWT check, DynamoDB store, AES-GCM, input schemas
frontend/                 static HTML/CSS/JS (no build step), GeoNames city list
infra/                    Terraform (local state)
docs/                     admin guide, API, calculation settings, numerology rules, validation report
```

## Licence

AGPL-3.0 (see `LICENSE`), because the app links the Swiss Ephemeris under its AGPL option. The hosted app links to its source in this repository (served at `/LICENSE.txt`), which meets the AGPL's source-offer requirement. City data © GeoNames, CC BY 4.0.
