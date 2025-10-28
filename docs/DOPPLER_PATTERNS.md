# Doppler Credential Management Patterns

**Intent**: Document zero-exposure credential workflows with Doppler.

## Core Principle: Atomic Secrets

**❌ NEVER**: Monolithic tracking URI

```bash
export MLFLOW_TRACKING_URI="http://user:password@host:5000"
```

**✅ ALWAYS**: Atomic secrets

```bash
# Stored in Doppler separately
MLFLOW_HOST=mlflow.eonlabs.com
MLFLOW_PORT=5000
MLFLOW_USERNAME=eonlabs
MLFLOW_PASSWORD=<secure>

# Reconstructed at runtime (never logged)
export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT"
```

## Benefits

1. **Zero-exposure workflow**: Credentials never displayed in logs/output
2. **Rotation safety**: MLFLOW_PASSWORD_OLD for 30-day rollback
3. **Audit trail**: Doppler activity logs track all access
4. **Multi-environment**: dev/staging/prod configs
5. **Team collaboration**: Shared secrets without credential sharing

## Setup

### One-time Doppler Configuration

```bash
# Login to Doppler
doppler login

# Create secrets
doppler secrets set MLFLOW_HOST="mlflow.eonlabs.com" \
  --project claude-config --config dev

doppler secrets set MLFLOW_PORT="5000" \
  --project claude-config --config dev

doppler secrets set MLFLOW_USERNAME="eonlabs" \
  --project claude-config --config dev

doppler secrets set MLFLOW_PASSWORD="<secure>" \
  --project claude-config --config dev
```

### Verification

```bash
# List secrets (values hidden)
doppler secrets --project claude-config --config dev

# Test MLflow access
doppler run --project claude-config --config dev -- bash -c \
  'export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT" && \
   uvx mlflow experiments search'
```

## Python Integration

### MLflowCLI Library Pattern

```python
from mlflow_cli_agent import MLflowCLI

# Automatic Doppler integration
client = MLflowCLI(environment="dev")

# Tracking URI constructed internally
uri = client.get_tracking_uri()
# Returns: http://eonlabs:***@mlflow.eonlabs.com:5000
```

### Manual Doppler Access

```python
import subprocess

def get_tracking_uri_from_doppler(project="claude-config", config="dev"):
    cmd = [
        "doppler", "secrets", "download",
        "--project", project,
        "--config", config,
        "--format", "env-no-quotes",
        "--no-file"
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, check=True)

    secrets = {}
    for line in result.stdout.strip().split('\n'):
        if '=' in line:
            key, value = line.split('=', 1)
            secrets[key] = value

    required = ["MLFLOW_HOST", "MLFLOW_PORT", "MLFLOW_USERNAME", "MLFLOW_PASSWORD"]
    missing = [key for key in required if key not in secrets]

    if missing:
        raise RuntimeError(f"Missing required secrets: {', '.join(missing)}")

    return f"http://{secrets['MLFLOW_USERNAME']}:{secrets['MLFLOW_PASSWORD']}@{secrets['MLFLOW_HOST']}:{secrets['MLFLOW_PORT']}"
```

## Credential Rotation

```bash
# 1. Set new password
doppler secrets set MLFLOW_PASSWORD="<new-password>" \
  --project claude-config --config dev

# 2. Keep old password for rollback (30-day window)
doppler secrets set MLFLOW_PASSWORD_OLD="<old-password>" \
  --project claude-config --config dev

# 3. Test new credentials
doppler run --project claude-config --config dev -- \
  mlflow-agent experiments

# 4. After 30 days, delete old password
doppler secrets delete MLFLOW_PASSWORD_OLD \
  --project claude-config --config dev
```

## Multi-Environment Pattern

See `MULTI_ENVIRONMENT_SETUP.md` for:

- Creating staging/prod Doppler configs
- Environment switching via MLFLOW_ENV
- Per-environment credential management

## Production Validation

**Instance**: http://mlflow.eonlabs.com:5000
**Status**: ✅ OPERATIONAL (verified 2025-10-27)
**Credentials**: Stored in `doppler://claude-config/dev`
**Access**: Read-only, non-disruptive

## SLOs

- **Availability**: Fails fast if Doppler unavailable or secrets missing
- **Correctness**: All required secrets validated before URI construction
- **Observability**: Secret keys logged (not values), clear error messages
- **Maintainability**: Single abstraction for all credential access

## Archived Documentation

Detailed guides archived in `archive/doppler/`:

- `DOPPLER_MLFLOW_BEST_PRACTICES.md` - Best practices (60KB)
- `COMPANY_MLFLOW_VALIDATION.md` - Production validation

## Related Documentation

- **`MULTI_ENVIRONMENT_SETUP.md`** - Multi-environment setup
- **`RESEARCH.md`** - Credential pattern evaluation
- **`QUICK_START.md`** - Doppler quick start
