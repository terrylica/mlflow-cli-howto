#!/bin/bash
# Test script for connecting to company MLflow instance
# Authentication: HTTP Basic Auth via Doppler secrets

set -euo pipefail

# Retrieve credentials from Doppler
echo "Retrieving credentials from Doppler (claude-config/dev)..."
eval "$(doppler secrets download --project claude-config --config dev --format env-no-quotes --no-file | grep -E '^(MLFLOW_HOST|MLFLOW_PORT|MLFLOW_USERNAME|MLFLOW_PASSWORD)=')"

# Validate required secrets exist
if [[ -z "${MLFLOW_HOST:-}" || -z "${MLFLOW_PORT:-}" || -z "${MLFLOW_USERNAME:-}" || -z "${MLFLOW_PASSWORD:-}" ]]; then
    echo "ERROR: Missing required Doppler secrets"
    echo "Required: MLFLOW_HOST, MLFLOW_PORT, MLFLOW_USERNAME, MLFLOW_PASSWORD"
    exit 1
fi

# Construct URLs
BASE_URL="http://${MLFLOW_HOST}:${MLFLOW_PORT}"
MLFLOW_TRACKING_URI="http://${MLFLOW_USERNAME}:${MLFLOW_PASSWORD}@${MLFLOW_HOST}:${MLFLOW_PORT}"
export MLFLOW_TRACKING_URI

echo "=== Testing MLflow CLI Connection to Company Instance ==="
echo "Tracking URI: ${BASE_URL}"
echo "Authentication: HTTP Basic Auth via Doppler (claude-config/dev)"
echo ""

echo "Test 1: List experiments (using REST API fallback)"
echo "-----------------------------------------------------"
curl -s -u "${MLFLOW_USERNAME}:${MLFLOW_PASSWORD}" \
  "${BASE_URL}/api/2.0/mlflow/experiments/search?max_results=3" | \
  grep -o '"name":"[^"]*"' | head -5
echo ""

echo "Test 2: Get first experiment details"
echo "-----------------------------------------------------"
EXP_ID="31"
curl -s -u "${MLFLOW_USERNAME}:${MLFLOW_PASSWORD}" \
  "${BASE_URL}/api/2.0/mlflow/experiments/get?experiment_id=$EXP_ID" | \
  head -20
echo ""

echo "Test 3: Search runs in experiment"
echo "-----------------------------------------------------"
curl -s -u "${MLFLOW_USERNAME}:${MLFLOW_PASSWORD}" \
  -X POST \
  -H "Content-Type: application/json" \
  -d "{\"experiment_ids\": [\"$EXP_ID\"], \"max_results\": 3}" \
  "${BASE_URL}/api/2.0/mlflow/runs/search" | \
  grep -o '"run_id":"[^"]*"' | head -3
echo ""

echo "=== Connection Test Complete ==="
