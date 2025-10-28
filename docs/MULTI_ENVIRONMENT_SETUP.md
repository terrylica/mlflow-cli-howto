# Multi-Environment Setup Guide

## Intent

Enable separation of dev/staging/prod MLflow environments via `MLFLOW_ENV` variable without code changes.

## Prerequisites

- Doppler CLI installed (`brew install doppler`)
- Doppler authentication (`doppler login`)
- Access to `claude-config` Doppler project

## Environment Configuration

All environments defined in `config/mlflow_config.yaml`:

- **dev**: Development environment (default)
- **staging**: Pre-production validation environment
- **prod**: Production MLflow instance

## Doppler Configuration Setup

### Dev Environment (Already Configured)

```bash
doppler secrets --project claude-config --config dev
# Contains: MLFLOW_HOST, MLFLOW_PORT, MLFLOW_USERNAME, MLFLOW_PASSWORD
```

### Staging Environment (To Be Created)

```bash
# 1. Create staging config
doppler configs create staging --project claude-config

# 2. Set staging MLflow credentials
doppler secrets set MLFLOW_HOST="mlflow-staging.example.com" \
  --project claude-config --config staging

doppler secrets set MLFLOW_PORT="5000" \
  --project claude-config --config staging

doppler secrets set MLFLOW_USERNAME="<staging-user>" \
  --project claude-config --config staging

doppler secrets set MLFLOW_PASSWORD="<staging-password>" \
  --project claude-config --config staging
```

### Production Environment (To Be Created)

```bash
# 1. Create prod config
doppler configs create prod --project claude-config

# 2. Set production MLflow credentials
doppler secrets set MLFLOW_HOST="mlflow.eonlabs.com" \
  --project claude-config --config prod

doppler secrets set MLFLOW_PORT="5000" \
  --project claude-config --config prod

doppler secrets set MLFLOW_USERNAME="<prod-user>" \
  --project claude-config --config prod

doppler secrets set MLFLOW_PASSWORD="<prod-password>" \
  --project claude-config --config prod
```

## Usage

### CLI Tool

```bash
# Use default environment (dev)
mlflow-agent experiments

# Use staging environment
MLFLOW_ENV=staging mlflow-agent experiments

# Use production environment
MLFLOW_ENV=prod mlflow-agent experiments

# Or with flag
mlflow-agent --environment=staging experiments
```

### Python API

```python
from mlflow_cli_agent import MLflowCLI

# Use default environment
client = MLflowCLI()

# Use specific environment
staging_client = MLflowCLI(environment="staging")
prod_client = MLflowCLI(environment="prod")
```

## Validation

Verify environment switching:

```bash
# Should show "Using environment: dev"
mlflow-agent experiments 2>&1 | head -1

# Should show "Using environment: staging"
MLFLOW_ENV=staging mlflow-agent experiments 2>&1 | head -1

# Should show "Using environment: prod"
MLFLOW_ENV=prod mlflow-agent experiments 2>&1 | head -1
```

## SLO Compliance

- **Availability**: Fails fast if environment not found in config
- **Correctness**: Each environment maps to dedicated Doppler config
- **Observability**: CLI logs active environment to stderr
- **Maintainability**: Single config file (`config/mlflow_config.yaml`) for all environments

## Credential Rotation

To rotate credentials for an environment:

```bash
# 1. Set new password
doppler secrets set MLFLOW_PASSWORD="<new-password>" \
  --project claude-config --config <environment>

# 2. Optional: Keep old password for rollback (30-day window)
doppler secrets set MLFLOW_PASSWORD_OLD="<old-password>" \
  --project claude-config --config <environment>

# 3. Test new credentials
MLFLOW_ENV=<environment> mlflow-agent experiments
```

## Troubleshooting

### Error: Environment 'staging' not found in config

**Cause**: Doppler config not created or config file outdated

**Solution**: Create Doppler config following steps above, verify `config/mlflow_config.yaml` includes environment

### Error: Missing required Doppler secrets

**Cause**: One or more of MLFLOW_HOST/PORT/USERNAME/PASSWORD not set

**Solution**: Run doppler secrets list to verify, set missing secrets:

```bash
doppler secrets list --project claude-config --config <environment>
```
