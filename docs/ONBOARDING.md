# Team Onboarding Guide

**Intent**: Get new team members productive with MLflow CLI in 15 minutes.

**Target Time**: 15 minutes (down from 2 hours)

## Prerequisites

- Python 3.12+
- Doppler CLI installed (`brew install doppler`)
- Access to `claude-config` Doppler project

## Quick Start (15 minutes)

### Step 1: Clone and Install (3 minutes)

```bash
# Clone repository
cd /Users/terryli/eon/mlflow-cli-howto

# Install package
uv sync

# Verify installation
uv run mlflow-agent --version
# Expected: mlflow-agent, version 0.1.0
```

### Step 2: Verify Doppler Access (2 minutes)

```bash
# Login to Doppler (one-time)
doppler login

# Verify credentials exist
doppler secrets --project claude-config --config dev
# Should show: MLFLOW_HOST, MLFLOW_PORT, MLFLOW_USERNAME, MLFLOW_PASSWORD
```

### Step 3: Test MLflow Access (2 minutes)

```bash
# List experiments (uses default dev environment)
uv run mlflow-agent experiments

# Expected output: 14 experiments including crypto_backtest, crypto_training
```

### Step 4: Learn Core Commands (5 minutes)

```bash
# 1. Discover experiments by pattern
uv run mlflow-agent discover --pattern "crypto_.*"

# 2. List runs in an experiment
uv run mlflow-agent runs 1

# 3. Get run details
uv run mlflow-agent describe <run_id>

# 4. Switch environments
MLFLOW_ENV=staging uv run mlflow-agent experiments
```

### Step 5: Run Analysis Scripts (3 minutes)

```bash
# Find best model by Calmar ratio
uv run python find_best_model.py

# Analyze per-symbol performance
uv run python analyze_per_symbol.py --min-calmar 0.02
```

## Key Files to Know

1. **`config/mlflow_config.yaml`** - Environment configuration (dev/staging/prod)
2. **`START_HERE.md`** - Navigation hub for all documentation
3. **`MLFLOW_INSTANCE_SUMMARY.md`** - Production instance details
4. **`MULTI_ENVIRONMENT_SETUP.md`** - Multi-environment setup guide

## Common Tasks

### Switch to Production Environment

```bash
MLFLOW_ENV=prod uv run mlflow-agent experiments
```

### Filter Runs by Metrics

```python
from mlflow_cli_agent import MLflowCLI

client = MLflowCLI(environment="dev")
result = client.run_command(["runs", "list", "--experiment-id", "1"])
print(result.stdout)
```

### Discover Experiments Dynamically

```bash
# No hardcoded experiment IDs needed!
uv run mlflow-agent discover --pattern "backtest"
```

## SLO Expectations

- **Availability**: Commands fail fast with clear errors if credentials missing
- **Correctness**: All operations produce identical results to raw MLflow CLI
- **Observability**: Environment logged to stderr on every command
- **Maintainability**: Zero hardcoded URLs or experiment IDs in your code

## Troubleshooting

### Error: "Config file not found"

**Cause**: Running from wrong directory

**Fix**: `cd /Users/terryli/eon/mlflow-cli-howto`

### Error: "Missing required Doppler secrets"

**Cause**: Doppler not configured or wrong project

**Fix**:

```bash
doppler secrets --project claude-config --config dev
# Verify MLFLOW_* secrets exist
```

### Error: "Environment 'staging' not found"

**Cause**: Staging Doppler config not created yet

**Fix**: See `MULTI_ENVIRONMENT_SETUP.md` for staging setup instructions

## Next Steps

After onboarding:

1. **Read**: `START_HERE.md` for full documentation navigation
2. **Explore**: Run `uv run mlflow-agent --help` to see all commands
3. **Experiment**: Try filtering runs in `crypto_backtest` experiment (ID: 1)
4. **Contribute**: Add new analysis scripts using `MLflowCLI` library

## Team Contact

For questions or issues:

- Check `REFACTORING_STATUS.md` for current project status
- Review `refactoring-plan.yaml` for planned changes
- Consult `CLAUDE.md` for project conventions

## Success Criteria

You've successfully onboarded when you can:

- ✅ List all MLflow experiments
- ✅ Discover experiments by pattern
- ✅ Run analysis scripts without errors
- ✅ Switch between dev/staging/prod environments
- ✅ Understand zero-hardcoded-IDs pattern

**Target completion time**: 15 minutes
