---
name: mlflow
description: Query MLflow tracking server for experiments, runs, metrics, and artifacts. Find best models by performance metrics (Calmar ratio, Sharpe ratio, max drawdown). Detect overfitting via train/test metric gaps. Use when working with MLflow experiments, model evaluation, hyperparameter analysis, or when user mentions mlflow, experiments, runs, metrics, model selection, calmar ratio, overfitting detection, or crypto trading models.
allowed-tools: Read, Grep, Bash
---

# MLflow Experiment Query and Analysis

Query MLflow tracking server (http://mlflow.eonlabs.com:5000) for experiment runs, metrics, parameters, and model artifacts. Analyze model performance using risk-adjusted metrics for crypto trading strategies.

## Workspace Context

**Location**: `/Users/terryli/eon/mlflow-cli-howto/`

**Version**: Refactoring plan v1.0.5 (see `.plan/refactoring-plan.yaml`)

**Documentation**: Hub-and-spoke architecture with `docs/START_HERE.md` as entry point

**Implementation**: mlflow-cli-agent package v0.1.0 with discover command

## Instructions

### 1. Access MLflow Tracking Server

Use mlflow-agent CLI with Doppler credential injection:

```bash
cd /Users/terryli/eon/mlflow-cli-howto
uv run mlflow-agent experiments
```

All commands use atomic secrets pattern (MLFLOW_HOST, MLFLOW_PORT, MLFLOW_USERNAME, MLFLOW_PASSWORD) from `doppler://claude-config/dev`.

### 2. Discover Experiments Dynamically

Use discover command to avoid hardcoded experiment IDs:

```bash
# Pattern matching
uv run mlflow-agent discover --pattern "crypto_.*"

# Latest experiments
uv run mlflow-agent discover --latest
```

Exit code: 0 on success, 1 on no matches (fail-fast).

### 3. Query Run Metrics

List runs from experiment:

```bash
uv run mlflow-agent runs <experiment_id>
```

Get detailed run metadata (JSON):

```bash
uv run mlflow-agent describe <run_id>
```

### 4. Find Best Performing Model

Execute analysis script:

```bash
uv run python scripts/find_best_model.py --experiment-id 1 --max-runs 30
```

Selection criteria:

- Primary: `calmar_test` (Calmar ratio, higher is better)
- Secondary: `max_dd_test` < 0.25 (max drawdown threshold)
- Filters: FINISHED status only

### 5. Detect Overfitting

Execute per-symbol analysis:

```bash
uv run python scripts/analyze_per_symbol.py --min-calmar 0.02
```

Overfitting detection:

- Compare `calmar_train` vs `calmar_test`
- Gap > 0.05 indicates overfitting
- Flag runs for review

### 6. Analyze Model Performance

Key metrics for crypto trading models:

- `calmar_test`: Calmar ratio (risk-adjusted return / max drawdown)
- `sharpe_test`: Sharpe ratio (excess return / volatility)
- `max_dd_test`: Maximum drawdown (percentage, lower is better)
- `cr_test`: Cumulative return

Preferred ranges:

- Calmar ratio: 0.02-0.15 (production threshold: 0.02)
- Max drawdown: <25%
- Train/test gap: <0.05 (overfitting threshold)

### 7. Reference Documentation

For detailed information:

- Production instance details: See `reference.md`
- Usage patterns: See `examples.md`
- Quick start: Read `docs/QUICK_START.md`
- Research findings: Read `docs/RESEARCH.md`
- Credential patterns: Read `docs/DOPPLER_PATTERNS.md`

### 8. Multi-Environment Switching

Switch environments via MLFLOW_ENV:

```bash
# Development (default)
uv run mlflow-agent experiments

# Staging
MLFLOW_ENV=staging uv run mlflow-agent experiments

# Production
MLFLOW_ENV=prod uv run mlflow-agent experiments
```

Configuration: `config/mlflow_config.yaml` (dev/staging/prod)

## Security Requirements

1. **Credential Management**: Use Doppler atomic secrets pattern only. Never expose MLFLOW_TRACKING_URI with embedded credentials.

2. **Read-Only Operations**: All commands are non-destructive. No create/update/delete operations on production instance.

3. **Fail-Fast**: Commands exit with code 1 on errors. No silent failures or fallback defaults.

4. **Input Validation**: Experiment IDs and run IDs validated before API calls.

## SLOs

**Availability**: Commands fail fast with clear error messages if Doppler unavailable or credentials missing.

**Correctness**: All metric values and run metadata match production MLflow server exactly.

**Observability**: Environment (dev/staging/prod) logged to stderr on every command.

**Maintainability**: Zero hardcoded experiment IDs via discover command. Zero hardcoded credentials via Doppler.

## Validation

Test skill functionality:

```bash
# Verify installation
uv run mlflow-agent --version
# Expected: mlflow-agent, version 0.1.0

# Test experiment discovery
uv run mlflow-agent discover --pattern "crypto_.*"
# Expected: List of matching experiments with IDs

# Run test suite
uv run pytest -v
# Expected: 26 tests passing
```

## Version History

- **v1.0.5** (2025-10-28): Workspace organization complete
- **v1.0.4** (2025-10-27): Documentation consolidation (25→12 files)
- **v1.0.3** (2025-10-27): Multi-environment configuration
- **v1.0.2** (2025-10-27): MLflowCLI library and discover command
- **v1.0.1** (2025-10-27): Doppler security patterns implemented
- **v1.0.0** (2025-10-27): Initial research completed (9.0/10 rating)

## References

Production instance specifications and command taxonomy in `reference.md`.

Usage examples and workflow patterns in `examples.md`.

Complete research findings in `docs/RESEARCH.md` (consolidated from 6 files).
