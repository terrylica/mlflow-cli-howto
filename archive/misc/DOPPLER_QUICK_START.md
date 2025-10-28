# MLflow + Doppler - Quick Start Guide

**TL;DR: Store MLflow credentials in Doppler the right way**

---

## Why Doppler? (vs your current approach)

### ❌ Current Approach (Exposed Credentials)

```bash
export MLFLOW_TRACKING_URI="http://eonlabs:<password>@mlflow.eonlabs.com:5000"
```

**Problems:**

- Password visible in shell history
- Hardcoded in scripts (committed to git)
- No rotation history
- No audit trail

---

### ✅ Doppler Approach (Zero Exposure)

```bash
# Store once (secure)
./setup_mlflow_doppler.sh

# Use everywhere (safe)
doppler run -p claude-config -c dev -- uvx mlflow experiments search
```

**Benefits:**

- ✅ Credentials never displayed
- ✅ Encrypted at rest and in transit
- ✅ Rotation history with notes
- ✅ Audit trail (who accessed when)
- ✅ Multi-environment (dev/staging/prod)
- ✅ Team collaboration

---

## Quick Setup (5 minutes)

### Step 1: Run Setup Script

```bash
cd /tmp/mlflow-cli-ai-agent-research
./setup_mlflow_doppler.sh
```

**What it does:**

1. Prompts for credentials (password hidden)
2. Stores atomically in Doppler (MLFLOW_HOST, MLFLOW_PORT, MLFLOW_USERNAME, MLFLOW_PASSWORD)
3. Adds documentation notes
4. Tests connection

**Output:**

```
MLflow Doppler Setup (Zero Exposure)

Doppler Configuration:
  Project [claude-config]:
  Config [dev]:

Enter MLflow credentials:
  Host: mlflow.eonlabs.com
  Port [5000]:
  Username: eonlabs
  Password: ********

✓ Credentials stored
✓ Documentation added
✓ Test passed
```

---

### Step 2: Add Helper Functions (Optional)

**Add to `~/.zshrc`:**

```bash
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
```

**Reload shell:**

```bash
source ~/.zshrc
```

---

### Step 3: Use It!

**Method 1: Doppler run (recommended for scripts)**

```bash
doppler run -p claude-config -c dev -- uvx mlflow experiments search
doppler run -p claude-config -c dev -- uv run your_script.py
```

**Method 2: Shell helper (recommended for CLI)**

```bash
mlflow_env claude-config dev
uvx mlflow experiments search
uvx mlflow runs list --experiment-id 31
```

**Method 3: One-liner (quick testing)**

```bash
mlflow_run claude-config dev uvx mlflow experiments search
```

---

## Usage Examples

### List Experiments

```bash
# With doppler run
doppler run -p claude-config -c dev -- uvx mlflow experiments search

# With shell helper
mlflow_env claude-config dev
uvx mlflow experiments search
```

---

### Get Run Details

```bash
# Replace with actual run ID from your instance
mlflow_run claude-config dev uvx mlflow runs describe --run-id a1a5986d969f4fa1af9450da20377c2c
```

---

### Python Script with Doppler

**Create `mlflow_analysis.py`:**

```python
#!/usr/bin/env python3
"""MLflow analysis with Doppler credentials"""

# /// script
# dependencies = ["mlflow", "pandas"]
# ///

import os
import mlflow
from mlflow.tracking import MlflowClient

# Reconstruct tracking URI from Doppler-injected env vars
host = os.environ['MLFLOW_HOST']
port = os.environ['MLFLOW_PORT']
username = os.environ['MLFLOW_USERNAME']
password = os.environ['MLFLOW_PASSWORD']

tracking_uri = f"http://{username}:{password}@{host}:{port}"
mlflow.set_tracking_uri(tracking_uri)

# Your analysis code
client = MlflowClient()
experiments = client.search_experiments()

print("Experiments:")
for exp in experiments:
    print(f"  - {exp.name}")
```

**Run with Doppler:**

```bash
doppler run -p claude-config -c dev -- uv run mlflow_analysis.py
```

---

## Verify Setup

### Check Stored Secrets

```bash
# View all secrets
doppler secrets -p claude-config -c dev

# View specific secret (masked)
doppler secrets get MLFLOW_PASSWORD -p claude-config -c dev

# View documentation notes
doppler secrets get MLFLOW_PASSWORD -p claude-config -c dev --plain
```

---

### Test Connection

```bash
# Quick test
doppler run -p claude-config -c dev -- uvx mlflow experiments search

# Full test (Python API)
doppler run -p claude-config -c dev -- uv run test_company_mlflow_python.py
```

**Expected output:**

```
✅ Found 5 experiments
   - crypto_training_1756710000000 (ID: 31)
   - model_refresh (ID: 30)
   - backtest (ID: 29)
```

---

## Security Improvements

### Current → Doppler Comparison

| Aspect           | Current (Export)       | Doppler                |
| ---------------- | ---------------------- | ---------------------- |
| **Storage**      | Shell history, scripts | Encrypted vault        |
| **Visibility**   | Plaintext in logs      | Masked in dashboard    |
| **Rotation**     | Manual find/replace    | Versioned with notes   |
| **Audit**        | None                   | Full access logs       |
| **Sharing**      | Copy/paste password    | Share project access   |
| **Environments** | Duplicate in 3 places  | Configs (dev/stg/prod) |

---

### Next Security Steps

1. **Enable HTTPS** (high priority)

   ```bash
   # Update port to 443
   echo '443' | doppler secrets set MLFLOW_PORT -p claude-config -c dev --silent

   # Test
   doppler run -p claude-config -c dev -- uvx mlflow experiments search
   ```

2. **Rotate Password** (quarterly)

   ```bash
   # Generate new password
   openssl rand -base64 20 | tr -d '/+=' | cut -c1-20

   # Store in Doppler
   echo 'new-password' | doppler secrets set MLFLOW_PASSWORD -p claude-config -c dev --silent

   # Update MLflow server
   # (Apache config, nginx, etc.)
   ```

3. **Set Up Multi-Environment** (dev/staging/prod)

   ```bash
   # Create staging config
   doppler configs create staging -p claude-config

   # Copy from dev
   doppler secrets download -p claude-config -c dev --no-file | \
     doppler secrets upload -p claude-config -c staging

   # Update password for staging
   echo 'staging-password' | doppler secrets set MLFLOW_PASSWORD -p claude-config -c staging --silent
   ```

---

## Troubleshooting

### "Config not found"

```bash
# List available projects
doppler projects

# List configs in project
doppler configs -p claude-config

# Expected: dev, staging, production
```

---

### "Authentication failed"

```bash
# Test individual secrets
doppler secrets get MLFLOW_HOST -p claude-config -c dev --plain
doppler secrets get MLFLOW_PORT -p claude-config -c dev --plain
doppler secrets get MLFLOW_USERNAME -p claude-config -c dev --plain

# Test with curl
curl -u "$(doppler secrets get MLFLOW_USERNAME --plain -p claude-config -c dev):$(doppler secrets get MLFLOW_PASSWORD --plain -p claude-config -c dev)" \
  "http://$(doppler secrets get MLFLOW_HOST --plain -p claude-config -c dev):$(doppler secrets get MLFLOW_PORT --plain -p claude-config -c dev)/api/2.0/mlflow/experiments/search?max_results=1"
```

---

### "Cannot connect"

```bash
# Check network
ping $(doppler secrets get MLFLOW_HOST --plain -p claude-config -c dev)

# Check port
nc -zv $(doppler secrets get MLFLOW_HOST --plain -p claude-config -c dev) \
  $(doppler secrets get MLFLOW_PORT --plain -p claude-config -c dev)
```

---

## Migration Checklist

### From Export to Doppler

- [ ] Run `./setup_mlflow_doppler.sh`
- [ ] Test connection with `doppler run`
- [ ] Add helper functions to `~/.zshrc`
- [ ] Update scripts to use `doppler run` or helpers
- [ ] Remove hardcoded credentials from scripts
- [ ] Remove `export MLFLOW_TRACKING_URI` from shell config
- [ ] Verify shell history is clean
- [ ] Document rotation schedule

---

## Quick Reference

### Daily Usage

```bash
# CLI (one-time per session)
mlflow_env claude-config dev
uvx mlflow experiments search

# Scripts (every time)
doppler run -p claude-config -c dev -- uv run script.py
```

---

### View Documentation

```bash
# View all secrets with notes
doppler secrets -p claude-config -c dev

# View specific note
doppler secrets get MLFLOW_PASSWORD -p claude-config -c dev

# Dashboard
open https://dashboard.doppler.com
```

---

### Rotate Password

```bash
# Store old
doppler secrets get MLFLOW_PASSWORD --plain -p claude-config -c dev | \
  doppler secrets set MLFLOW_PASSWORD_OLD -p claude-config -c dev --silent

# Generate new
openssl rand -base64 20 | tr -d '/+=' | cut -c1-20 | \
  doppler secrets set MLFLOW_PASSWORD -p claude-config -c dev --silent

# Update server (Apache/nginx config)

# Test
mlflow_env claude-config dev && uvx mlflow experiments search
```

---

## Documentation

**Complete guides:**

- **Best Practices:** `/tmp/mlflow-cli-ai-agent-research/DOPPLER_MLFLOW_BEST_PRACTICES.md` (18KB)
- **Production Validation:** `/tmp/mlflow-cli-ai-agent-research/COMPANY_MLFLOW_VALIDATION.md` (15KB)
- **Final Report:** `/tmp/mlflow-cli-ai-agent-research/FINAL_REPORT.md` (52KB)

**Your existing patterns:**

- **AWS Workflow:** `~/.claude/skills/credentials/doppler-workflows/AWS_WORKFLOW.md`
- **Telegram API:** `~/.claude/automation/lychee/docs/DOPPLER_SECRETS.md`

---

**Setup complete! Start using Doppler for secure MLflow credentials.** ✅
