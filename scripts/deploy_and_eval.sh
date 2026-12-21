#!/usr/bin/env bash
# Deploy the current checkout, then run the eval set against the live URL.
# Usage: bash scripts/deploy_and_eval.sh [intent-count]
set -euo pipefail

PROJECT=project-dd912713-b94b-4d25-805
SERVICE=twiggy-genie
REGION=asia-south1
URL=https://twiggy-genie-288992283305.asia-south1.run.app
COUNT="${1:-25}"

git pull -q
gcloud run deploy "$SERVICE" --project "$PROJECT" --source . --region "$REGION" --allow-unauthenticated --quiet
rm -f evals/partial.jsonl
python3 scripts/run_evals.py --base-url "$URL" --limit "$COUNT" > /tmp/evals.log 2>&1 || true
echo EVAL_FINISHED >> /tmp/evals.log
