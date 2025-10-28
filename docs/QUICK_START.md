# MLflow CLI Quick Start Guide

**Intent**: Get started with MLflow CLI in 5 minutes.

## Installation

```bash
# Install package
cd /Users/terryli/eon/mlflow-cli-howto
uv sync

# Verify
uv run mlflow-agent --version
```

## Basic Commands

### List Experiments

```bash
uv run mlflow-agent experiments
```

### Discover Experiments by Pattern

```bash
uv run mlflow-agent discover --pattern "crypto_.*"
```

### List Runs in Experiment

```bash
uv run mlflow-agent runs 1
```

### Get Run Details

```bash
uv run mlflow-agent describe <run_id>
```

## Python API

```python
from mlflow_cli_agent import MLflowCLI

# Initialize client
client = MLflowCLI()

# Run MLflow command
result = client.run_command(["experiments", "search"])
print(result.stdout)
```

## Environment Switching

```bash
# Dev (default)
uv run mlflow-agent experiments

# Staging
MLFLOW_ENV=staging uv run mlflow-agent experiments

# Production
MLFLOW_ENV=prod uv run mlflow-agent experiments
```

## Doppler Setup

```bash
# Login (one-time)
doppler login

# Verify credentials
doppler secrets --project claude-config --config dev
```

## Common Tasks

### Find Best Model

```bash
uv run python find_best_model.py --experiment-id 1 --max-runs 30
```

### Per-Symbol Analysis

```bash
uv run python analyze_per_symbol.py --min-calmar 0.02
```

## Next Steps

- **Full Guide**: See `ONBOARDING.md` for 15-minute onboarding
- **Research**: See `RESEARCH.md` for MLflow CLI evaluation
- **Navigation**: See `START_HERE.md` for all documentation

## Archived Guides

Detailed guides archived in `archive/misc/`:

- `AI_AGENT_QUICK_REFERENCE.md` - AI agent integration examples
- `QUICK_REFERENCE.md` - Command reference
- `DOPPLER_QUICK_START.md` - Doppler setup guide
