# MLflow Production Instance Reference

Technical specifications for MLflow tracking server and command taxonomy.

## Production Instance

**URL**: http://mlflow.eonlabs.com:5000

**Credentials**: Stored in `doppler://claude-config/dev`

- MLFLOW_HOST=mlflow.eonlabs.com
- MLFLOW_PORT=5000
- MLFLOW_USERNAME=eonlabs
- MLFLOW_PASSWORD=<secure>

**Access**: Read-only, non-destructive operations only

**Status**: Operational (verified 2025-10-27)

**Validation**: `uv run mlflow-agent experiments` returns 14+ experiments

## Available Experiments

| ID  | Name                          | Purpose                | Runs |
| --- | ----------------------------- | ---------------------- | ---- |
| 1   | crypto_backtest               | Backtest runs          | 100+ |
| 11  | crypto_training               | Main training pipeline | -    |
| 29  | backtest                      | General backtest       | -    |
| 30  | model_refresh                 | Model retraining       | -    |
| 9   | xgbc_capital_allocation       | Capital allocation     | -    |
| 3   | commodity_training            | Commodity models       | -    |
| 4   | touchstone_service            | Service integration    | -    |
| 7   | crypto_retrain                | Retraining pipeline    | -    |
| 0   | Default                       | Default experiment     | -    |
| 2   | crypto_training_1712160000000 | Timestamped training   | -    |
| 22  | crypto_training_1745816767856 | Timestamped training   | -    |
| 26  | crypto_training_1748707200000 | Timestamped training   | -    |
| 27  | crypto_training_1714530327856 | Timestamped training   | -    |
| 31  | crypto_training_1756710000000 | Timestamped training   | -    |

**Discovery**: Use `uv run mlflow-agent discover --pattern "crypto_.*"` to query dynamically.

## Model Characteristics

**Trading Symbols**: BTC, ETH, SOL, AVAX (Binance exchange)

**Model Format**: TensorFlow/Keras (.h5 files)

**Prediction Directions**:

- Long position models: `*.long.*.h5`
- Short position models: `*.short.*.h5`

**Naming Convention**:

```
YYYY_MM_DD_HH_MM.{long|short}.{interval}.vp{volume}.{strategy}.{source}.{features}.{stage}.h5

Example:
2024_02_16_19_39.long.2h.vp720.ASEB.sonata.fs_ohlcv_size79_v1.test.h5
├── 2024_02_16_19_39: Timestamp
├── long: Trading direction (long/short)
├── 2h: Prediction interval
├── vp720: Volume profile parameter
├── ASEB: Strategy identifier
├── sonata: Source system
├── fs_ohlcv_size79_v1: Feature set (OHLCV, 79 features, version 1)
└── test: Stage (test/train/prod)
```

## Performance Metrics

### Risk-Adjusted Metrics (Primary)

**calmar_test**: Calmar ratio = annualized_return / max_drawdown

- Range: 0.02-0.15 (typical production models)
- Threshold: 0.02 minimum for production deployment
- Higher is better (reward/risk ratio)

**sharpe_test**: Sharpe ratio = (mean_return - risk_free_rate) / std_deviation

- Higher is better
- Measures excess return per unit of volatility

**max_dd_test**: Maximum drawdown percentage

- Range: 0.15-0.35 (typical)
- Threshold: <0.25 preferred (25% maximum loss)
- Lower is better

**cr_test**: Cumulative return (total return over test period)

- Measured as decimal (e.g., 0.15 = 15% return)

### Overfitting Detection

Compare training vs test metrics:

**Gap Calculation**: `abs(calmar_train - calmar_test)`

**Overfitting Threshold**: Gap > 0.05

**Action**: Flag runs with excessive train/test divergence for review

### Secondary Metrics

- **volatility_test**: Price volatility (standard deviation)
- **win_rate_test**: Percentage of profitable trades
- **profit_factor_test**: Gross profit / gross loss ratio

## Command Taxonomy

### Top 5 Commands (AI Agent Priority)

**1. `mlflow runs describe --run-id <id>`**

- Output: JSON with info, data.metrics, data.params, data.tags
- Use: Extract complete run metadata
- Example: `uv run mlflow-agent describe 4b6783a1efec4d80a5f923d11a1ca0d9`

**2. `mlflow runs list --experiment-id <id>`**

- Output: Table format (requires parsing)
- Use: Browse experiment runs
- Example: `uv run mlflow-agent runs 1`

**3. `mlflow experiments search`**

- Output: Table format
- Use: List all experiments (abstracted via mlflow-agent discover)
- Example: `uv run mlflow-agent experiments`

**4. `mlflow traces search --experiment-id <id> --output json`**

- Output: JSON with trace hierarchy
- Use: Query GenAI/LLM traces (not used in crypto trading models)

**5. `mlflow experiments csv --experiment-id <id>`**

- Output: CSV with all metrics/params as columns
- Use: Bulk data export for analysis

### JSON Output Support Matrix

| Command            | JSON | CSV | Table | Notes                          |
| ------------------ | ---- | --- | ----- | ------------------------------ |
| runs describe      | ✅   | ❌  | ❌    | Complete run metadata          |
| runs list          | ❌   | ❌  | ✅    | Requires table parsing         |
| experiments search | ❌   | ❌  | ✅    | Use discover command instead   |
| experiments csv    | ❌   | ✅  | ❌    | Bulk export                    |
| traces search      | ✅   | ❌  | ✅    | GenAI tracing (not applicable) |
| traces get         | ✅   | ❌  | ❌    | Trace details (not applicable) |
| artifacts list     | ✅   | ❌  | ❌    | Model artifacts                |

### Field Extraction

Reduce data transfer by 90%+ using field extraction:

```bash
mlflow traces search --experiment-id 123 \
  --extract-fields "info.trace_id,info.execution_duration_ms" \
  --output json
```

## Credential Patterns

### Atomic Secrets Architecture

**Avoid**: Monolithic tracking URI with embedded credentials

```bash
# ❌ NEVER
export MLFLOW_TRACKING_URI="http://user:password@host:5000"
```

**Use**: Atomic secrets reconstructed at runtime

```bash
# ✅ ALWAYS
# Stored separately in Doppler
MLFLOW_HOST=mlflow.eonlabs.com
MLFLOW_PORT=5000
MLFLOW_USERNAME=eonlabs
MLFLOW_PASSWORD=<secure>

# Reconstructed in process memory (never logged)
export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT"
```

### Benefits

1. **Zero-exposure**: Credentials piped directly, never displayed in logs
2. **Rotation safety**: MLFLOW_PASSWORD_OLD for 30-day rollback window
3. **Audit trail**: Doppler activity logs track all secret access
4. **Multi-environment**: Separate dev/staging/prod configs
5. **Team collaboration**: Shared secrets without credential sharing

### Setup Script

One-time per environment:

```bash
cd /Users/terryli/eon/mlflow-cli-howto
./scripts/validation/setup_mlflow_doppler.sh
```

Prompts for credentials (password hidden), stores in Doppler, tests connection.

## Multi-Environment Configuration

**Config File**: `config/mlflow_config.yaml`

**Environments**:

- `dev`: Development (default)
- `staging`: Pre-production
- `prod`: Production

**Switching**:

```bash
# Development (default)
uv run mlflow-agent experiments

# Staging
MLFLOW_ENV=staging uv run mlflow-agent experiments

# Production
MLFLOW_ENV=prod uv run mlflow-agent experiments
```

**Doppler Mapping**:

- dev → `doppler://claude-config/dev`
- staging → `doppler://claude-config/staging`
- prod → `doppler://claude-config/prod`

## MLflowCLI Library

**Package**: mlflow-cli-agent v0.1.0

**Installation**: `uv sync` in repository root

**Python API**:

```python
from mlflow_cli_agent import MLflowCLI

# Initialize with environment
client = MLflowCLI(environment="dev")

# Run command
result = client.run_command(["experiments", "search"])
print(result.stdout)

# Get tracking URI (credentials masked)
uri = client.get_tracking_uri()
# Returns: http://eonlabs:***@mlflow.eonlabs.com:5000
```

**CLI Tool**:

```bash
uv run mlflow-agent --help
uv run mlflow-agent experiments
uv run mlflow-agent runs <experiment_id>
uv run mlflow-agent describe <run_id>
uv run mlflow-agent discover --pattern "crypto_.*"
```

## Discovery Command

**Purpose**: Eliminate hardcoded experiment IDs

**Implementation**: `src/mlflow_cli_agent/cli.py:127-217`

**Usage**:

```bash
# Pattern matching (regex)
uv run mlflow-agent discover --pattern "crypto_.*"

# Latest experiments
uv run mlflow-agent discover --latest
```

**Behavior**:

- Fetches all experiments via `mlflow experiments search`
- Applies regex pattern matching on experiment names
- Returns table with experiment IDs and names
- Exit code 0 on matches, 1 on no matches (fail-fast)

**Observability**: Logs match count to stderr

## Test Suite

**Location**: `tests/`

**Coverage**: 26 tests, 65%+ code coverage

**Categories**:

- Config tests: 15 tests (environment validation, YAML parsing)
- Core tests: 6 tests (MLflowCLI initialization, Doppler integration)
- Discovery tests: 5 tests (pattern matching, fail-fast behavior)

**Execution**:

```bash
uv run pytest -v                    # All tests
uv run pytest tests/test_discovery.py  # Discovery only
```

## Research Findings

**Rating**: 9.0/10 for AI agent suitability

**Strengths**:

- Native JSON output for critical commands
- Field extraction (90%+ data reduction)
- Production-validated (http://mlflow.eonlabs.com:5000)
- Zero-hardcoded-IDs pattern

**Limitations**:

- Some commands table-only (runs list, experiments search)
- No streaming/real-time (poll-based only)

**Research Duration**: 16+ hours (2025-10-25 to 2025-10-27)

**Documentation**: 12 active files (25→12 consolidation, 52% reduction)

**Implementation Time**: 9.5 hours vs 42 hours estimated (77% faster)

## Version History

- **v1.0.5** (2025-10-28): Workspace organization (docs/, scripts/, .plan/)
- **v1.0.4** (2025-10-27): Documentation consolidation (25→12 files)
- **v1.0.3** (2025-10-27): Multi-environment configuration
- **v1.0.2** (2025-10-27): MLflowCLI library and discover command
- **v1.0.1** (2025-10-27): Doppler security patterns
- **v1.0.0** (2025-10-27): Initial research complete

See `.plan/refactoring-plan.yaml` for complete changelog.
