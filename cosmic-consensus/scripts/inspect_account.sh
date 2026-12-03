#!/usr/bin/env bash
# Read-only check before and after deploying. Uses only free APIs (no Cost Explorer calls).
set -euo pipefail
REGION="${REGION:-ap-south-1}"
echo "== Caller identity"
aws sts get-caller-identity --output table
echo
echo "If the account or role above belongs to an employer or client, STOP now."
echo
echo "== Free Tier usage (forecast vs limit)"
aws freetier get-free-tier-usage --region us-east-1 \
  --query 'freeTierUsages[].[service,usageType,actualUsageAmount,forecastedUsageAmount,limit]' --output table || true
echo
echo "== Lambda account concurrency"
aws lambda get-account-settings --region "$REGION" --query 'AccountLimit.ConcurrentExecutions'
echo "== Function reserved concurrency"
aws lambda get-function-concurrency --region "$REGION" --function-name cosmic-consensus 2>/dev/null || echo "(function not deployed)"
echo "== Budgets"
aws budgets describe-budgets --account-id "$(aws sts get-caller-identity --query Account --output text)" \
  --query 'Budgets[].[BudgetName,BudgetLimit.Amount,CalculatedSpend.ActualSpend.Amount]' --output table
