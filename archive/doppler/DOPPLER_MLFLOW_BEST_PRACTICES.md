# MLflow Credentials Management with Doppler - Best Practices

**Secure credential storage following established patterns**

**Date:** 2025-10-26
**Based on:** AWS Credentials workflow, Telegram API workflow

---

## Executive Summary

This guide shows how to store MLflow credentials in Doppler following your established security patterns:

✅ **Atomic secrets** (not composite URI)
✅ **Zero-exposure workflow** (pipe directly to Doppler)
✅ **Comprehensive documentation** (Doppler notes for context)
✅ **Rotation safety** (`_OLD` suffix for rollback)
✅ **Helper functions** (reconstruct URI dynamically)

**Key Principle:** Store credentials atomically, reconstruct URI at runtime.

---

## Recommended Approach: Atomic Secrets (Best Practice)

### Why Atomic Over Composite?

**❌ Bad: Composite URI** (embedded credentials)

```bash
# AVOID: Stores password in plaintext as part of URI
echo "http://eonlabs:<password>@mlflow.eonlabs.com:5000" | \
  doppler secrets set MLFLOW_TRACKING_URI --project claude-config --config dev
```

**Problems:**

- Password visible when printing URI
- Rotation requires URI reconstruction
- Harder to audit individual components
- Violates separation of concerns

**✅ Good: Atomic Secrets** (recommended)

```bash
# Store credentials separately
echo 'mlflow.eonlabs.com' | doppler secrets set MLFLOW_HOST --project claude-config --config dev --silent
echo '5000' | doppler secrets set MLFLOW_PORT --project claude-config --config dev --silent
echo 'eonlabs' | doppler secrets set MLFLOW_USERNAME --project claude-config --config dev --silent
echo '<password>' | doppler secrets set MLFLOW_PASSWORD --project claude-config --config dev --silent
```

**Benefits:**

- ✅ Rotate password without changing host/port
- ✅ Mask sensitive fields in Doppler dashboard
- ✅ Clear audit trail per component
- ✅ Follows AWS credentials pattern (ACCESS_KEY_ID + SECRET_ACCESS_KEY)
- ✅ Reuse components across environments (same host, different passwords)

---

## Doppler Project Structure

### Option 1: Add to Existing `claude-config` Project (Recommended)

**Project:** `claude-config`
**Config:** `dev` (or `staging`, `production`)

**Rationale:** MLflow is part of your AI agent tooling, like Telegram API

**Secrets:**

```
# MLflow Connection (4 atomic secrets)
MLFLOW_HOST                    # mlflow.eonlabs.com
MLFLOW_PORT                    # 5000
MLFLOW_USERNAME                # eonlabs
MLFLOW_PASSWORD                # <password>

# Rotation Safety (optional, for credential rotation)
MLFLOW_PASSWORD_OLD            # Previous password (30-day retention)

# Instance Metadata (optional, for documentation)
MLFLOW_INSTANCE_NAME           # "EonLabs Production"
MLFLOW_USE_CASE                # "Crypto trading model tracking"
MLFLOW_LAST_AUDIT_DATE         # Last connection verification
```

---

### Option 2: Dedicated `mlflow-credentials` Project

**Project:** `mlflow-credentials`
**Config:** `dev`, `production`

**Rationale:** Separate project if MLflow has dedicated team/rotation schedule

**Secrets:** Same as Option 1

**Use when:**

- Multiple environments with different credentials
- Separate rotation schedules from other tools
- Dedicated MLflow admin team

---

## Initial Setup Workflow (Zero Exposure)

### Phase 1: Store Credentials in Doppler

**Following AWS credentials pattern (pipe directly, never display):**

```bash
# Store host (not sensitive, but stored for consistency)
echo 'mlflow.eonlabs.com' | \
  doppler secrets set MLFLOW_HOST --project claude-config --config dev --silent

# Store port
echo '5000' | \
  doppler secrets set MLFLOW_PORT --project claude-config --config dev --silent

# Store username
echo 'eonlabs' | \
  doppler secrets set MLFLOW_USERNAME --project claude-config --config dev --silent

# Store password (SENSITIVE - piped directly)
echo '<password>' | \
  doppler secrets set MLFLOW_PASSWORD --project claude-config --config dev --silent
```

**✅ Zero exposure** - credentials never displayed on screen

---

### Phase 2: Document with Doppler Notes

**Following your AWS/Telegram pattern:**

```bash
# Document host
doppler secrets notes set MLFLOW_HOST \
  "MLflow tracking server hostname. Company production instance at EonLabs. \
   Used for crypto trading model tracking (BTC/USDT experiments). \
   HTTP Basic Auth enabled. Last verified $(date +%Y-%m-%d)." \
  --project claude-config --config dev

# Document port
doppler secrets notes set MLFLOW_PORT \
  "MLflow tracking server port. Default MLflow HTTP port. \
   Protocol: HTTP (consider upgrading to HTTPS with port 443)." \
  --project claude-config --config dev

# Document username
doppler secrets notes set MLFLOW_USERNAME \
  "MLflow HTTP Basic Auth username. Shared credential for team access. \
   Permissions: Full read/write to all experiments. \
   Rotation: Not required (change password instead)." \
  --project claude-config --config dev

# Document password (SENSITIVE)
doppler secrets notes set MLFLOW_PASSWORD \
  "PRIMARY - MLflow HTTP Basic Auth password. Created $(date +%Y-%m-%d). \
   Shared team credential for production MLflow instance. \
   Rotation schedule: Quarterly or after suspected exposure. \
   Last rotated: $(date +%Y-%m-%d). Security: Masked in dashboard." \
  --project claude-config --config dev
```

---

### Phase 3: Create Helper Functions

**Add to your shell profile (`~/.zshrc` or project-specific `.envrc`):**

```bash
# Function to reconstruct MLflow tracking URI from Doppler
mlflow_tracking_uri() {
    local project="${1:-claude-config}"
    local config="${2:-dev}"

    local host=$(doppler secrets get MLFLOW_HOST --plain --project "$project" --config "$config")
    local port=$(doppler secrets get MLFLOW_PORT --plain --project "$project" --config "$config")
    local user=$(doppler secrets get MLFLOW_USERNAME --plain --project "$project" --config "$config")
    local pass=$(doppler secrets get MLFLOW_PASSWORD --plain --project "$project" --config "$config")

    echo "http://${user}:${pass}@${host}:${port}"
}

# Function to set MLFLOW_TRACKING_URI environment variable
mlflow_env() {
    export MLFLOW_TRACKING_URI=$(mlflow_tracking_uri "$@")
    echo "✅ MLFLOW_TRACKING_URI set for ${1:-claude-config}/${2:-dev}"
}

# Function to run commands with MLflow credentials
mlflow_run() {
    local project="${1:-claude-config}"
    local config="${2:-dev}"
    shift 2

    MLFLOW_TRACKING_URI=$(mlflow_tracking_uri "$project" "$config") "$@"
}
```

**Usage:**

```bash
# Set environment variable
mlflow_env claude-config dev
uvx mlflow experiments search

# One-off command
mlflow_run claude-config dev uvx mlflow experiments search

# Get URI for debugging
mlflow_tracking_uri claude-config dev
# Output: http://eonlabs:<password>@mlflow.eonlabs.com:5000
```

---

## Usage Patterns

### Pattern 1: Doppler Run (Recommended for Scripts)

**Store reconstruction logic in script:**

```python
#!/usr/bin/env python3
"""MLflow operations with Doppler credentials"""

# /// script
# dependencies = ["mlflow"]
# ///

import os

# Reconstruct tracking URI from environment
host = os.environ.get('MLFLOW_HOST')
port = os.environ.get('MLFLOW_PORT')
username = os.environ.get('MLFLOW_USERNAME')
password = os.environ.get('MLFLOW_PASSWORD')

tracking_uri = f"http://{username}:{password}@{host}:{port}"
os.environ['MLFLOW_TRACKING_URI'] = tracking_uri

import mlflow
mlflow.set_tracking_uri(tracking_uri)

# Your MLflow operations here
experiments = mlflow.search_experiments()
for exp in experiments:
    print(f"Experiment: {exp.name}")
```

**Run with Doppler:**

```bash
doppler run --project claude-config --config dev -- uv run mlflow_script.py
```

**Benefits:**

- ✅ All 4 secrets injected as separate environment variables
- ✅ Script reconstructs URI at runtime
- ✅ Password never visible in script code
- ✅ Easy to test with different environments (dev/staging/prod)

---

### Pattern 2: Shell Helper (Recommended for CLI)

```bash
# Add to shell profile
alias mlflow-dev='mlflow_env claude-config dev'
alias mlflow-prod='mlflow_env claude-config production'

# Usage
mlflow-dev
uvx mlflow experiments search

# Or one-liner
mlflow_run claude-config dev uvx mlflow experiments search
```

---

### Pattern 3: Export from Doppler (Quick & Dirty)

```bash
# For quick testing (not recommended for production)
export MLFLOW_TRACKING_URI="http://$(doppler secrets get MLFLOW_USERNAME --plain -p claude-config -c dev):$(doppler secrets get MLFLOW_PASSWORD --plain -p claude-config -c dev)@$(doppler secrets get MLFLOW_HOST --plain -p claude-config -c dev):$(doppler secrets get MLFLOW_PORT --plain -p claude-config -c dev)"

uvx mlflow experiments search
```

**⚠️ Warning:** Password visible in shell history and `ps` output

---

## Credential Rotation Workflow

### When to Rotate

**Mandatory rotation:**

- ✅ Suspected credential exposure (logged in plaintext, sent via email, etc.)
- ✅ Team member departure with access
- ✅ Security audit findings

**Recommended rotation:**

- ⚠️ Quarterly (every 3 months)
- ⚠️ After major security incident (unrelated to MLflow)

---

### Rotation Steps (HTTP Basic Auth)

**MLflow HTTP Basic Auth rotation is simpler than AWS (no dual-key testing):**

#### Phase 1: Store Old Password

```bash
# Store old password for rollback safety
doppler secrets get MLFLOW_PASSWORD --plain --project claude-config --config dev | \
  doppler secrets set MLFLOW_PASSWORD_OLD --project claude-config --config dev --silent

# Document retention
doppler secrets notes set MLFLOW_PASSWORD_OLD \
  "DEPRECATED - Rotated $(date +%Y-%m-%d) due to [reason]. \
   Kept for 30-day rollback period. Delete after $(date -v+30d +%Y-%m-%d)." \
  --project claude-config --config dev
```

---

#### Phase 2: Generate and Store New Password

**Option A: Random password generation (recommended):**

```bash
# Generate strong password (20 chars, alphanumeric)
new_password=$(openssl rand -base64 20 | tr -d '/+=' | cut -c1-20)

# Store in Doppler (never displayed)
echo "$new_password" | \
  doppler secrets set MLFLOW_PASSWORD --project claude-config --config dev --silent

# ⚠️ IMPORTANT: Update password in MLflow instance immediately
# (Method depends on your MLflow deployment - Apache config, nginx, etc.)

# Document rotation
doppler secrets notes set MLFLOW_PASSWORD \
  "PRIMARY - Rotated $(date +%Y-%m-%d) due to [reason]. \
   Generated via openssl rand. Updated in MLflow Apache config. \
   Next rotation: $(date -v+90d +%Y-%m-%d) (quarterly schedule)." \
  --project claude-config --config dev

# Clear local variable (security)
unset new_password
```

**Option B: Manual password (if MLflow admin provides it):**

```bash
# Receive password from MLflow admin (via secure channel)
# Store directly in Doppler (never display)
read -s new_password  # Prompt for password (hidden input)
echo "$new_password" | \
  doppler secrets set MLFLOW_PASSWORD --project claude-config --config dev --silent
unset new_password
```

---

#### Phase 3: Test New Credential

```bash
# Test with Doppler
doppler run --project claude-config --config dev -- \
  uv run test_company_mlflow_python.py

# Expected output:
# ✅ ALL TESTS PASSED - Authentication Successful!

# Or test with shell helper
mlflow_env claude-config dev
uvx mlflow experiments search
```

---

#### Phase 4: Cleanup (After 30 Days)

```bash
# Verify new credential has been working for 30 days
doppler activity --project claude-config | grep MLFLOW_PASSWORD

# Delete old password from Doppler
doppler secrets delete MLFLOW_PASSWORD_OLD --project claude-config --config dev

# Note: No AWS IAM key deletion needed (HTTP Basic Auth is stateless)
```

---

## Security Considerations

### Current Setup Analysis

**Your Current Setup:**

```bash
export MLFLOW_TRACKING_URI="http://eonlabs:<password>@mlflow.eonlabs.com:5000"
```

**Security Assessment:**

| Issue                    | Risk Level | Mitigation                                      |
| ------------------------ | ---------- | ----------------------------------------------- |
| **HTTP (not HTTPS)**     | 🔴 HIGH    | Passwords transmitted in plaintext over network |
| **Embedded credentials** | 🟡 MEDIUM  | Visible in shell history, logs, error messages  |
| **Shared credential**    | 🟡 MEDIUM  | Cannot audit individual user access             |
| **Static password**      | 🟡 MEDIUM  | No expiration, no rotation history              |

---

### Recommended Improvements

#### Priority 1: Enable HTTPS (HIGH IMPACT)

**Before:**

```bash
http://eonlabs:password@mlflow.eonlabs.com:5000
```

**After:**

```bash
https://eonlabs:password@mlflow.eonlabs.com:443
```

**How to enable:**

1. Configure TLS/SSL cert for mlflow.eonlabs.com
2. Update MLflow server to listen on port 443
3. Update Doppler secrets (change MLFLOW_PORT to 443)
4. Test with `mlflow_env` helper

**Impact:**

- ✅ Encrypts password in transit
- ✅ Prevents credential interception
- ✅ Required for compliance (SOC 2, HIPAA, etc.)

---

#### Priority 2: Use Environment Variables (MEDIUM IMPACT)

**Before: Hardcoded in scripts**

```python
tracking_uri = "http://eonlabs:<password>@mlflow.eonlabs.com:5000"
```

**After: Load from Doppler**

```python
# Atomic approach (recommended)
host = os.environ['MLFLOW_HOST']
port = os.environ['MLFLOW_PORT']
username = os.environ['MLFLOW_USERNAME']
password = os.environ['MLFLOW_PASSWORD']
tracking_uri = f"http://{username}:{password}@{host}:{port}"
```

**Impact:**

- ✅ Credentials never in source code
- ✅ Easy rotation without code changes
- ✅ Separate dev/staging/prod environments

---

#### Priority 3: Rotate Credentials Quarterly (LOW IMPACT)

**Schedule:**

```bash
# Add to calendar
# Q1: January 1
# Q2: April 1
# Q3: July 1
# Q4: October 1

# Or use Doppler's built-in reminders
doppler secrets notes set MLFLOW_PASSWORD \
  "...Next rotation: $(date -v+90d +%Y-%m-%d)..."
```

---

## Multi-Environment Setup

### Scenario: Dev, Staging, Production

**Doppler Structure:**

```
Project: claude-config
├── Config: dev
│   ├── MLFLOW_HOST = mlflow-dev.eonlabs.com
│   ├── MLFLOW_PORT = 5000
│   ├── MLFLOW_USERNAME = eonlabs-dev
│   └── MLFLOW_PASSWORD = dev-password-xyz
├── Config: staging
│   ├── MLFLOW_HOST = mlflow-stg.eonlabs.com
│   ├── MLFLOW_PORT = 5000
│   ├── MLFLOW_USERNAME = eonlabs-stg
│   └── MLFLOW_PASSWORD = stg-password-abc
└── Config: production
    ├── MLFLOW_HOST = mlflow.eonlabs.com
    ├── MLFLOW_PORT = 5000
    ├── MLFLOW_USERNAME = eonlabs
    └── MLFLOW_PASSWORD = <password>
```

**Usage:**

```bash
# Development
doppler run --project claude-config --config dev -- uv run mlflow_script.py

# Staging
doppler run --project claude-config --config staging -- uv run mlflow_script.py

# Production
doppler run --project claude-config --config production -- uv run mlflow_script.py
```

---

## Integration with AI Agents

### Claude Code Integration

**Store helper in project `.envrc` (direnv):**

```bash
# .envrc
export DOPPLER_PROJECT="claude-config"
export DOPPLER_CONFIG="dev"

# Reconstruct MLFLOW_TRACKING_URI from Doppler
if command -v doppler &> /dev/null; then
    export MLFLOW_HOST=$(doppler secrets get MLFLOW_HOST --plain --silent 2>/dev/null || echo "localhost")
    export MLFLOW_PORT=$(doppler secrets get MLFLOW_PORT --plain --silent 2>/dev/null || echo "5000")
    export MLFLOW_USERNAME=$(doppler secrets get MLFLOW_USERNAME --plain --silent 2>/dev/null || echo "")
    export MLFLOW_PASSWORD=$(doppler secrets get MLFLOW_PASSWORD --plain --silent 2>/dev/null || echo "")

    if [ -n "$MLFLOW_USERNAME" ] && [ -n "$MLFLOW_PASSWORD" ]; then
        export MLFLOW_TRACKING_URI="http://${MLFLOW_USERNAME}:${MLFLOW_PASSWORD}@${MLFLOW_HOST}:${MLFLOW_PORT}"
    else
        export MLFLOW_TRACKING_URI="http://${MLFLOW_HOST}:${MLFLOW_PORT}"
    fi
fi
```

**Usage:**

```bash
# cd into project directory
cd /path/to/mlflow-project

# direnv loads .envrc automatically
# MLFLOW_TRACKING_URI is now set

# Claude Code can now use MLflow CLI
uvx mlflow experiments search
```

---

## Troubleshooting

### Issue: "Cannot connect to MLflow server"

**Debug steps:**

```bash
# 1. Verify Doppler secrets exist
doppler secrets --project claude-config --config dev

# 2. Test credential reconstruction
mlflow_tracking_uri claude-config dev

# 3. Test with curl
curl -u "$(doppler secrets get MLFLOW_USERNAME --plain -p claude-config -c dev):$(doppler secrets get MLFLOW_PASSWORD --plain -p claude-config -c dev)" \
  "http://$(doppler secrets get MLFLOW_HOST --plain -p claude-config -c dev):$(doppler secrets get MLFLOW_PORT --plain -p claude-config -c dev)/api/2.0/mlflow/experiments/search?max_results=1"

# 4. Check network connectivity
ping $(doppler secrets get MLFLOW_HOST --plain -p claude-config -c dev)
```

---

### Issue: "Authentication failed"

**Possible causes:**

1. **Password rotated in MLflow but not in Doppler**

   ```bash
   # Get password from MLflow admin
   # Update Doppler
   echo 'new-password' | doppler secrets set MLFLOW_PASSWORD --project claude-config --config dev --silent
   ```

2. **Wrong Doppler project/config**

   ```bash
   # List projects
   doppler projects

   # List configs
   doppler configs --project claude-config
   ```

3. **HTTP vs HTTPS mismatch**

   ```bash
   # Check if server requires HTTPS
   curl -I https://mlflow.eonlabs.com:443

   # Update MLFLOW_PORT if needed
   echo '443' | doppler secrets set MLFLOW_PORT --project claude-config --config dev --silent
   ```

---

## Comparison: Doppler vs Other Methods

### Method 1: Environment Variable File (`.env`)

**⚠️ NOT RECOMMENDED**

```bash
# .env
MLFLOW_TRACKING_URI=http://eonlabs:<password>@mlflow.eonlabs.com:5000
```

**Problems:**

- ❌ Credentials in plaintext file
- ❌ Easily committed to git
- ❌ No rotation history
- ❌ No access audit trail

---

### Method 2: Shell Config File (`~/.zshrc`)

**⚠️ NOT RECOMMENDED**

```bash
# ~/.zshrc
export MLFLOW_TRACKING_URI="http://eonlabs:<password>@mlflow.eonlabs.com:5000"
```

**Problems:**

- ❌ Credentials in plaintext config
- ❌ Synced via dotfiles repo → exposure risk
- ❌ Visible in shell history
- ❌ Hard to rotate

---

### Method 3: Doppler (RECOMMENDED) ✅

```bash
# Secrets stored in Doppler
doppler run --project claude-config --config dev -- uvx mlflow experiments search
```

**Benefits:**

- ✅ Encrypted at rest and in transit
- ✅ Access audit trail (who accessed when)
- ✅ Rotation history with notes
- ✅ Per-environment configs (dev/staging/prod)
- ✅ Team collaboration (shared secrets)
- ✅ Rollback capability (\_OLD suffix)

---

## Summary: Quick Reference

### Setup (One-Time)

```bash
# 1. Store credentials in Doppler (atomic)
echo 'mlflow.eonlabs.com' | doppler secrets set MLFLOW_HOST -p claude-config -c dev --silent
echo '5000' | doppler secrets set MLFLOW_PORT -p claude-config -c dev --silent
echo 'eonlabs' | doppler secrets set MLFLOW_USERNAME -p claude-config -c dev --silent
echo '<password>' | doppler secrets set MLFLOW_PASSWORD -p claude-config -c dev --silent

# 2. Add helper functions to ~/.zshrc
mlflow_tracking_uri() { ... }
mlflow_env() { ... }
mlflow_run() { ... }

# 3. Document with Doppler notes
doppler secrets notes set MLFLOW_PASSWORD "PRIMARY - Created $(date +%Y-%m-%d)..." -p claude-config -c dev
```

---

### Usage (Daily)

```bash
# Method 1: Doppler run (scripts)
doppler run -p claude-config -c dev -- uv run mlflow_script.py

# Method 2: Shell helper (CLI)
mlflow_env claude-config dev
uvx mlflow experiments search

# Method 3: One-liner
mlflow_run claude-config dev uvx mlflow runs list --experiment-id 31
```

---

### Rotation (Quarterly)

```bash
# 1. Store old password
doppler secrets get MLFLOW_PASSWORD --plain -p claude-config -c dev | \
  doppler secrets set MLFLOW_PASSWORD_OLD -p claude-config -c dev --silent

# 2. Generate and store new password
openssl rand -base64 20 | tr -d '/+=' | cut -c1-20 | \
  doppler secrets set MLFLOW_PASSWORD -p claude-config -c dev --silent

# 3. Update MLflow server password (Apache config, nginx, etc.)

# 4. Test new credential
mlflow_env claude-config dev && uvx mlflow experiments search

# 5. After 30 days: Delete old password
doppler secrets delete MLFLOW_PASSWORD_OLD -p claude-config -c dev
```

---

## Next Steps

### Immediate (This Week)

1. ✅ **Store credentials in Doppler** (atomic, zero-exposure)
2. ✅ **Add helper functions** to `~/.zshrc`
3. ✅ **Document with Doppler notes**
4. ✅ **Test with validation script** (`test_company_mlflow_python.py`)

### Short-Term (This Month)

1. ⚠️ **Enable HTTPS** on MLflow server (high security impact)
2. ⚠️ **Update all scripts** to use Doppler (remove hardcoded credentials)
3. ⚠️ **Set up multi-environment** (dev/staging/prod configs)

### Long-Term (This Quarter)

1. 🔄 **Implement quarterly rotation** (calendar reminders)
2. 🔄 **Audit access patterns** (Doppler activity logs)
3. 🔄 **Document rotation history** (update notes each rotation)

---

## Related Documentation

**This Research:**

- **Production Validation:** [`COMPANY_MLFLOW_VALIDATION.md`](/tmp/mlflow-cli-ai-agent-research/COMPANY_MLFLOW_VALIDATION.md)
- **Final Report:** [`FINAL_REPORT.md`](/tmp/mlflow-cli-ai-agent-research/FINAL_REPORT.md)

**Your Existing Patterns:**

- **AWS Credentials:** [`~/.claude/skills/credentials/doppler-workflows/AWS_WORKFLOW.md`](/Users/terryli/.claude/skills/credentials/doppler-workflows/AWS_WORKFLOW.md)
- **Telegram API:** [`~/.claude/automation/lychee/docs/DOPPLER_SECRETS.md`](/Users/terryli/.claude/automation/lychee/docs/DOPPLER_SECRETS.md)

**User Memory:**

- **Global Config:** [`~/.claude/CLAUDE.md`](/Users/terryli/.claude/CLAUDE.md)

---

**Last Updated:** 2025-10-26
**Status:** Ready for Implementation
