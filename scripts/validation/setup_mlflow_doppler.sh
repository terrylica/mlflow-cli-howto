#!/bin/bash
# MLflow Doppler Setup Script
# Stores MLflow credentials in Doppler following best practices
# Zero-exposure workflow - credentials piped directly to Doppler

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default values
DOPPLER_PROJECT="${DOPPLER_PROJECT:-claude-config}"
DOPPLER_CONFIG="${DOPPLER_CONFIG:-dev}"

echo "========================================"
echo "MLflow Doppler Setup (Zero Exposure)"
echo "========================================"
echo ""
echo "This script will:"
echo "  1. Store MLflow credentials in Doppler (atomic secrets)"
echo "  2. Add comprehensive documentation notes"
echo "  3. Create helper functions for your shell"
echo "  4. Test the connection"
echo ""
echo -e "${YELLOW}⚠️  Credentials will NEVER be displayed on screen${NC}"
echo ""

# Check prerequisites
command -v doppler >/dev/null 2>&1 || {
    echo -e "${RED}Error: doppler CLI not found${NC}"
    echo "Install: brew install dopplerhq/cli/doppler"
    exit 1
}

# Verify Doppler authentication
if ! doppler projects >/dev/null 2>&1; then
    echo -e "${RED}Error: Not authenticated with Doppler${NC}"
    echo "Run: doppler login"
    exit 1
fi

# Prompt for Doppler project/config
echo "Doppler Configuration:"
read -p "  Project [${DOPPLER_PROJECT}]: " input_project
DOPPLER_PROJECT="${input_project:-$DOPPLER_PROJECT}"

read -p "  Config [${DOPPLER_CONFIG}]: " input_config
DOPPLER_CONFIG="${input_config:-$DOPPLER_CONFIG}"

echo ""
echo -e "Using: ${GREEN}${DOPPLER_PROJECT}/${DOPPLER_CONFIG}${NC}"
echo ""

# Verify project/config exists
if ! doppler configs --project "$DOPPLER_PROJECT" >/dev/null 2>&1; then
    echo -e "${RED}Error: Project '${DOPPLER_PROJECT}' not found${NC}"
    echo "Available projects:"
    doppler projects
    exit 1
fi

# Prompt for credentials
echo "Enter MLflow credentials:"
echo ""

# Host
read -p "  Host (e.g., mlflow.eonlabs.com): " mlflow_host
if [ -z "$mlflow_host" ]; then
    echo -e "${RED}Error: Host is required${NC}"
    exit 1
fi

# Port
read -p "  Port [5000]: " mlflow_port
mlflow_port="${mlflow_port:-5000}"

# Username
read -p "  Username: " mlflow_username
if [ -z "$mlflow_username" ]; then
    echo -e "${RED}Error: Username is required${NC}"
    exit 1
fi

# Password (hidden input)
read -s -p "  Password: " mlflow_password
echo ""
if [ -z "$mlflow_password" ]; then
    echo -e "${RED}Error: Password is required${NC}"
    exit 1
fi

echo ""
echo -e "${GREEN}✓ Credentials collected${NC}"
echo ""

# Confirm before storing
echo "Ready to store credentials in Doppler:"
echo "  Project: ${DOPPLER_PROJECT}"
echo "  Config: ${DOPPLER_CONFIG}"
echo "  Host: ${mlflow_host}"
echo "  Port: ${mlflow_port}"
echo "  Username: ${mlflow_username}"
echo "  Password: ********"
echo ""
read -p "Continue? [y/N]: " confirm

if [[ ! "$confirm" =~ ^[Yy]$ ]]; then
    echo "Aborted."
    exit 0
fi

echo ""
echo "Storing credentials in Doppler..."

# Store credentials (zero exposure)
echo "$mlflow_host" | \
  doppler secrets set MLFLOW_HOST \
    --project "$DOPPLER_PROJECT" \
    --config "$DOPPLER_CONFIG" \
    --silent

echo "$mlflow_port" | \
  doppler secrets set MLFLOW_PORT \
    --project "$DOPPLER_PROJECT" \
    --config "$DOPPLER_CONFIG" \
    --silent

echo "$mlflow_username" | \
  doppler secrets set MLFLOW_USERNAME \
    --project "$DOPPLER_PROJECT" \
    --config "$DOPPLER_CONFIG" \
    --silent

echo "$mlflow_password" | \
  doppler secrets set MLFLOW_PASSWORD \
    --project "$DOPPLER_PROJECT" \
    --config "$DOPPLER_CONFIG" \
    --silent

echo -e "${GREEN}✓ Credentials stored${NC}"

# Add documentation notes
echo ""
echo "Adding documentation notes..."

doppler secrets notes set MLFLOW_HOST \
  "MLflow tracking server hostname. Production instance for crypto trading model tracking. HTTP Basic Auth enabled. Last verified $(date +%Y-%m-%d)." \
  --project "$DOPPLER_PROJECT" \
  --config "$DOPPLER_CONFIG" \
  >/dev/null

doppler secrets notes set MLFLOW_PORT \
  "MLflow tracking server port. Protocol: HTTP (consider upgrading to HTTPS with port 443)." \
  --project "$DOPPLER_PROJECT" \
  --config "$DOPPLER_CONFIG" \
  >/dev/null

doppler secrets notes set MLFLOW_USERNAME \
  "MLflow HTTP Basic Auth username. Shared credential for team access. Permissions: Full read/write. Rotation: Not required (rotate password instead)." \
  --project "$DOPPLER_PROJECT" \
  --config "$DOPPLER_CONFIG" \
  >/dev/null

doppler secrets notes set MLFLOW_PASSWORD \
  "PRIMARY - MLflow HTTP Basic Auth password. Created $(date +%Y-%m-%d) via setup script. Shared team credential. Rotation schedule: Quarterly or after exposure. Next rotation: $(date -v+90d +%Y-%m-%d 2>/dev/null || date -d '+90 days' +%Y-%m-%d). Security: Masked in dashboard." \
  --project "$DOPPLER_PROJECT" \
  --config "$DOPPLER_CONFIG" \
  >/dev/null

echo -e "${GREEN}✓ Documentation added${NC}"

# Test connection
echo ""
echo "Testing connection..."

# Create test script
cat > /tmp/test_mlflow_doppler.py <<'EOF'
#!/usr/bin/env python3
"""Test MLflow connection with Doppler credentials"""

# /// script
# dependencies = ["mlflow", "requests"]
# ///

import os
import sys

try:
    # Reconstruct tracking URI
    host = os.environ.get('MLFLOW_HOST')
    port = os.environ.get('MLFLOW_PORT')
    username = os.environ.get('MLFLOW_USERNAME')
    password = os.environ.get('MLFLOW_PASSWORD')

    if not all([host, port, username, password]):
        print("❌ Error: Missing environment variables")
        print("   Expected: MLFLOW_HOST, MLFLOW_PORT, MLFLOW_USERNAME, MLFLOW_PASSWORD")
        sys.exit(1)

    tracking_uri = f"http://{username}:{password}@{host}:{port}"
    os.environ['MLFLOW_TRACKING_URI'] = tracking_uri

    import mlflow
    from mlflow.tracking import MlflowClient

    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)

    # Test: List experiments
    experiments = client.search_experiments(max_results=3)

    print(f"✅ Connection successful!")
    print(f"   Found {len(experiments)} experiments")
    for exp in experiments:
        print(f"   - {exp.name} (ID: {exp.experiment_id})")

    sys.exit(0)

except Exception as e:
    print(f"❌ Connection failed: {str(e)}")
    sys.exit(1)
EOF

# Run test with Doppler
if doppler run \
  --project "$DOPPLER_PROJECT" \
  --config "$DOPPLER_CONFIG" \
  -- uv run /tmp/test_mlflow_doppler.py 2>/dev/null; then
    echo ""
    echo -e "${GREEN}✓ Test passed${NC}"
else
    echo ""
    echo -e "${YELLOW}⚠️  Test failed - check credentials and network${NC}"
fi

# Clean up test script
rm -f /tmp/test_mlflow_doppler.py

# Output helper functions
echo ""
echo "========================================"
echo "Setup Complete!"
echo "========================================"
echo ""
echo "Credentials stored in Doppler:"
echo "  ${DOPPLER_PROJECT}/${DOPPLER_CONFIG}"
echo ""
echo "Usage patterns:"
echo ""
echo "  1. Doppler run (scripts):"
echo "     doppler run -p ${DOPPLER_PROJECT} -c ${DOPPLER_CONFIG} -- uv run script.py"
echo ""
echo "  2. Shell helper (add to ~/.zshrc):"
echo ""
cat <<'HELPERS'
     # MLflow Doppler helpers
     mlflow_tracking_uri() {
         local project="${1:-claude-config}"
         local config="${2:-dev}"
         local host=$(doppler secrets get MLFLOW_HOST --plain -p "$project" -c "$config")
         local port=$(doppler secrets get MLFLOW_PORT --plain -p "$project" -c "$config")
         local user=$(doppler secrets get MLFLOW_USERNAME --plain -p "$project" -c "$config")
         local pass=$(doppler secrets get MLFLOW_PASSWORD --plain -p "$project" -c "$config")
         echo "http://${user}:${pass}@${host}:${port}"
     }

     mlflow_env() {
         export MLFLOW_TRACKING_URI=$(mlflow_tracking_uri "$@")
         echo "✅ MLFLOW_TRACKING_URI set for ${1:-claude-config}/${2:-dev}"
     }

     mlflow_run() {
         local project="${1:-claude-config}"
         local config="${2:-dev}"
         shift 2
         MLFLOW_TRACKING_URI=$(mlflow_tracking_uri "$project" "$config") "$@"
     }
HELPERS
echo ""
echo "  3. Quick usage (after adding helpers):"
echo "     mlflow_env ${DOPPLER_PROJECT} ${DOPPLER_CONFIG}"
echo "     uvx mlflow experiments search"
echo ""
echo "Documentation:"
echo "  - Best Practices: /tmp/mlflow-cli-ai-agent-research/DOPPLER_MLFLOW_BEST_PRACTICES.md"
echo "  - View secrets: doppler secrets -p ${DOPPLER_PROJECT} -c ${DOPPLER_CONFIG}"
echo "  - Dashboard: https://dashboard.doppler.com"
echo ""
