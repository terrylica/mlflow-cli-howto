# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## Repository Purpose

This is a **research repository** containing comprehensive documentation on MLflow CLI integration with AI agents. It includes production-validated patterns for secure credential management (Doppler) and practical integration examples for crypto trading model operations.

**Key Achievement**: MLflow CLI scored 9.0/10 for AI agent suitability with verified read-only access to production instance at http://mlflow.eonlabs.com:5000.

---

## Quick Start for AI Agents

### Essential Reading (5 minutes)

1. **docs/START_HERE.md** - Navigation hub with all paths
2. **docs/MLFLOW_INSTANCE_SUMMARY.md** - Production instance details with 14+ experiments
3. **docs/QUICK_START.md** - 5-minute quick start guide

### Production Access Commands

All MLflow CLI commands use Doppler for secure credential injection:

```bash
# Set MLFLOW_TRACKING_URI from Doppler credentials
doppler run --project claude-config --config dev -- bash -c \
  'export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT" && \
   uvx mlflow <command>'
```

**Examples:**

```bash
# List experiments
doppler run --project claude-config --config dev -- bash -c \
  'export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT" && \
   uvx mlflow experiments search'

# List runs in experiment
doppler run --project claude-config --config dev -- bash -c \
  'export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT" && \
   uvx mlflow runs list --experiment-id 1'

# Get run details (JSON)
doppler run --project claude-config --config dev -- bash -c \
  'export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT" && \
   uvx mlflow runs describe --run-id <run_id>'
```

---

## Repository Architecture

### Document Organization (Hub-and-Spoke)

**Hub**: docs/START_HERE.md - central navigation with 8 document categories

**Spokes** (by priority):

1. **Getting Started**: Quick start guides, executive summary
2. **Credential Management**: Doppler integration (zero-exposure workflow)
3. **MLflow CLI Research**: Command taxonomy, JSON output support matrix
4. **AI-Friendly CLI Design**: General patterns from industry leaders (GitHub CLI)
5. **Terminal Enhancement**: OSC sequences for hyperlinks/clipboard (Ghostty validated)
6. **Production Validation**: Company instance analysis (crypto trading models)
7. **Implementation Code**: Python examples, shell helpers
8. **Meta-Documentation**: Research methodology, refactoring plans

### Key Files and Their Purpose

**Navigation & Setup:**

- `docs/START_HERE.md` - Entry point with all paths
- `docs/QUICK_START.md` - 5-minute quick start guide
- `docs/ONBOARDING.md` - 15-minute team onboarding
- `scripts/validation/setup_mlflow_doppler.sh` - Automated Doppler configuration

**Production Data:**

- `docs/MLFLOW_INSTANCE_SUMMARY.md` - Live instance analysis (14+ experiments)

**Implementation:**

- `scripts/AI_AGENT_INTEGRATION_EXAMPLES.py` - Copy-paste Python examples (MLflowCLI class)
- `scripts/validation/test_company_mlflow_python.py` - Validation script

**Research:**

- `docs/RESEARCH.md` - Consolidated research summary (6 files → 1)
- `docs/CLI_ANALYSIS.md` - CLI design patterns analysis
- `docs/DOPPLER_PATTERNS.md` - Secure credential patterns
- `docs/METRICS_GUIDE.md` - Model selection metrics guide

---

## Production MLflow Instance

### Instance Details

- **URL**: http://mlflow.eonlabs.com:5000
- **Credentials**: Stored in `doppler://claude-config/dev` (MLFLOW_HOST, MLFLOW_PORT, MLFLOW_USERNAME, MLFLOW_PASSWORD)
- **Access**: Read-only, non-disruptive
- **Status**: ✅ OPERATIONAL (verified 2025-10-27)

### Available Experiments (14+)

| ID  | Name                          | Purpose                   |
| --- | ----------------------------- | ------------------------- |
| 1   | crypto_backtest               | Backtest runs (100+ runs) |
| 11  | crypto_training               | Main training pipeline    |
| 29  | backtest                      | General backtest          |
| 30  | model_refresh                 | Model retraining          |
| 9   | xgbc_capital_allocation       | Capital allocation        |
| 3   | commodity_training            | Commodity models          |
| 4   | touchstone_service            | Service integration       |
| 7   | crypto_retrain                | Retraining pipeline       |
| 0   | Default                       | Default MLflow experiment |
| 2   | crypto_training_1712160000000 | Timestamped training      |
| 22  | crypto_training_1745816767856 | Timestamped training      |
| 26  | crypto_training_1748707200000 | Timestamped training      |
| 27  | crypto_training_1714530327856 | Timestamped training      |
| 31  | crypto_training_1756710000000 | Timestamped training      |

### Model Characteristics

**Trading Symbols**: BTC, ETH, SOL, AVAX (Binance)

**Key Metrics** (for model selection):

- `calmar_test` - Calmar ratio (risk-adjusted return, higher is better)
- `sharpe_test` - Sharpe ratio (risk-adjusted return, higher is better)
- `max_dd_test` - Maximum drawdown (lower is better, <25% preferred)
- `cr_test` - Cumulative return

**Model Types**:

- Long position models (_.long._.h5)
- Short position models (_.short._.h5)
- TensorFlow/Keras format

**Model Naming Convention**:

```
YYYY_MM_DD_HH_MM.{long|short}.{interval}.vp{volume}.{strategy}.{source}.{features}.{stage}.h5

Example:
2024_02_16_19_39.long.2h.vp720.ASEB.sonata.fs_ohlcv_size79_v1.test.h5
├── 2024_02_16_19_39: Timestamp
├── long: Trading direction
├── 2h: Prediction interval
├── vp720: Volume profile parameter
├── ASEB: Strategy name
├── sonata: Source system
├── fs_ohlcv_size79_v1: Feature set (OHLCV, 79 features, v1)
└── test: Stage (test/train/prod)
```

---

## Common AI Agent Tasks

### 1. Find Best Performing Model

Query crypto_backtest (experiment ID: 1), extract runs with highest `calmar_test` and `max_dd_test < 0.25`:

```python
# See scripts/AI_AGENT_INTEGRATION_EXAMPLES.py for complete implementation
from mlflow_agent import MLflowAgent

agent = MLflowAgent()
best_model = agent.get_best_model(experiment_id="1", metric="calmar_test")
print(f"Best model: {best_model.model_name} (Calmar: {best_model.calmar_test})")
```

### 2. Detect Overfitting

Compare train vs test metrics:

```python
overfitting_runs = agent.monitor_overfitting(experiment_id="1")
# Flags runs where (calmar_train - calmar_test) > 0.05
```

### 3. List Recent Runs

```bash
doppler run --project claude-config --config dev -- bash -c \
  'export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT" && \
   uvx mlflow runs list --experiment-id 1' | head -20
```

### 4. Get Run Details (JSON)

```bash
doppler run --project claude-config --config dev -- bash -c \
  'export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT" && \
   uvx mlflow runs describe --run-id 4b6783a1efec4d80a5f923d11a1ca0d9'
```

Returns JSON with:

- `info`: run_id, status, timestamps, experiment_id
- `data.metrics`: calmar_test, sharpe_test, max_dd_test, etc.
- `data.params`: model_name, target_symbols, pred_interval
- `data.tags`: user, source, git commit

---

## MLflow CLI Command Reference

### Top 5 Commands for AI Agents

1. **`mlflow runs describe --run-id <id>`** - Complete run metadata (JSON)
2. **`mlflow runs list --experiment-id <id>`** - List runs (table format)
3. **`mlflow experiments search`** - List all experiments (table format)
4. **`mlflow traces search --experiment-id <id> --output json`** - Query GenAI traces (JSON)
5. **`mlflow experiments csv --experiment-id <id>`** - Bulk CSV export

### JSON Output Support

| Command            | JSON | CSV | Table |
| ------------------ | ---- | --- | ----- |
| runs describe      | ✅   | ❌  | ❌    |
| runs list          | ❌   | ❌  | ✅    |
| experiments search | ❌   | ❌  | ✅    |
| experiments csv    | ❌   | ✅  | ❌    |
| traces search      | ✅   | ❌  | ✅    |
| traces get         | ✅   | ❌  | ❌    |
| artifacts list     | ✅   | ❌  | ❌    |

**Note**: For commands without JSON support, parse table output or use CSV export.

### Field Extraction (90%+ data reduction)

```bash
# Extract specific fields from traces
mlflow traces search --experiment-id 123 \
  --extract-fields "info.trace_id,info.execution_duration_ms" \
  --output json
```

---

## Credential Management (Doppler)

### Architecture: Atomic Secrets

**❌ NEVER use monolithic URIs:**

```bash
# BAD - credentials exposed in one string
export MLFLOW_TRACKING_URI="http://user:password@host:5000"
```

**✅ ALWAYS use atomic secrets:**

```bash
# GOOD - stored in Doppler separately
MLFLOW_HOST=mlflow.eonlabs.com
MLFLOW_PORT=5000
MLFLOW_USERNAME=eonlabs
MLFLOW_PASSWORD=<secure>

# Reconstructed at runtime (never logged)
export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT"
```

### Benefits

- ✅ Zero-exposure workflow (credentials never displayed)
- ✅ Rotation safety (MLFLOW_PASSWORD_OLD for 30-day rollback)
- ✅ Audit trail (Doppler activity logs)
- ✅ Multi-environment (dev/staging/prod)
- ✅ Team collaboration

### Setup Script

Run once per environment:

```bash
./setup_mlflow_doppler.sh
# Prompts for credentials (password hidden)
# Stores in doppler://claude-config/dev
# Tests connection
```

### Helper Functions (Optional)

Add to `~/.zshrc`:

```bash
mlflow_env() {
    local project="${1:-claude-config}"
    local config="${2:-dev}"
    eval $(doppler secrets download --project "$project" --config "$config" --format env-no-quotes --no-file | \
           grep -E "^(MLFLOW_HOST|MLFLOW_PORT|MLFLOW_USERNAME|MLFLOW_PASSWORD)=")
    export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT"
}

mlflow_run() {
    doppler run --project claude-config --config dev -- bash -c \
      "export MLFLOW_TRACKING_URI=\"http://\$MLFLOW_USERNAME:\$MLFLOW_PASSWORD@\$MLFLOW_HOST:\$MLFLOW_PORT\" && uvx mlflow $*"
}
```

---

## Python Implementation Patterns

### MLflowCLI Class (scripts/AI_AGENT_INTEGRATION_EXAMPLES.py)

```python
class MLflowCLI:
    """Abstraction layer for MLflow CLI operations."""

    def __init__(self, tracking_uri: str):
        self.tracking_uri = tracking_uri
        self.env = os.environ.copy()
        self.env["MLFLOW_TRACKING_URI"] = tracking_uri

    def _run_command(self, args: List[str], parse_json: bool = False):
        """Execute MLflow CLI command via subprocess."""
        cmd = ["mlflow"] + args
        result = subprocess.run(cmd, capture_output=True, text=True, env=self.env)
        if result.returncode != 0:
            raise RuntimeError(f"MLflow command failed: {result.stderr}")
        return json.loads(result.stdout) if parse_json else result.stdout
```

### Example Workflows (7 implemented)

1. **get_run_details()** - Extract complete run metadata
2. **search_traces()** - Query GenAI traces with filtering
3. **export_experiment_csv()** - Bulk data export
4. **compare_runs()** - Side-by-side comparison
5. **monitor_failed_runs()** - Error detection
6. **auto_select_best_model()** - Calmar ratio ranking
7. **analyze_overfitting()** - Train/test gap detection

See `scripts/AI_AGENT_INTEGRATION_EXAMPLES.py` for complete implementations (600+ lines).

---

## Testing

### Validation Scripts

**Python validation**:

```bash
# Test production instance access
python scripts/validation/test_company_mlflow_python.py
# Expected: Lists 5 experiments, verifies authentication
```

**Shell validation**:

```bash
# Test Doppler + MLflow integration
./scripts/validation/test_company_mlflow.sh
# Expected: Lists experiments via Doppler credentials
```

### Local Test Data

- `mlruns/` directory contains local MLflow tracking store
- Created during research for offline testing
- Not connected to production instance

---

## Research Methodology

This repository represents 16+ hours of empirical research (2025-10-25 to 2025-10-27):

1. **Command Taxonomy**: Tested 50+ MLflow CLI commands
2. **JSON Output Validation**: Verified 5 command categories
3. **Production Validation**: Tested against http://mlflow.eonlabs.com:5000
4. **Doppler Integration**: Implemented zero-exposure credential workflow
5. **Terminal Enhancement**: Verified OSC sequences in Ghostty + Zellij

**Statistics**:

- 45 files (~400KB)
- 19 markdown documents (~300KB)
- 7 Python/shell scripts (~50KB)
- 10,000+ lines of documentation

---

## Development Workflow

### For AI Agents Working in This Repository

**DO**:

- Use read-only MLflow CLI commands (list, describe, search)
- Leverage Doppler for credential injection
- Parse JSON outputs from `runs describe`, `traces search`
- Reference docs/MLFLOW_INSTANCE_SUMMARY.md for experiment IDs
- Use scripts/AI_AGENT_INTEGRATION_EXAMPLES.py as implementation guide

**DON'T**:

- Modify production MLflow data (create/delete/update operations)
- Display credentials in output (always use Doppler)
- Hardcode experiment IDs (they're timestamped and change)
- Skip validation of JSON parsing (use try/except)

### Adding New Features

1. Read relevant documentation (docs/START_HERE.md → specific guides)
2. Test against local mlruns/ first
3. Validate with test scripts before production use
4. Update docs/MLFLOW_INSTANCE_SUMMARY.md if discovering new experiments
5. Follow Doppler patterns for any credential access

---

## Key Insights for Future Instances

### MLflow CLI Characteristics

**Strengths**:

- Native JSON output for critical commands (runs describe, traces search/get)
- Field extraction reduces data transfer 90%+
- AI-specific features (MCP server, Claude integration, autolog)
- Production-validated with real crypto trading workloads

**Limitations**:

- Some commands table-only (runs list, experiments search) - requires parsing
- No streaming/real-time - poll-based only
- `experiments search --output json` doesn't exist (use default table output)

### Production Environment

- **14+ experiments** with hundreds of runs
- **Primary use case**: Crypto trading model evaluation (BTC/ETH/SOL/AVAX)
- **Key decision metric**: Calmar ratio (risk-adjusted return)
- **Overfitting detection**: Compare calmar_train vs calmar_test (>0.05 gap = problem)
- **Model selection criteria**: High Calmar, low max drawdown (<25%)

### Terminal Enhancement (Optional)

This repo includes research on OSC sequences for:

- OSC 8: Clickable MLflow URLs (Cmd+click in Ghostty)
- OSC 52: Copy run IDs to clipboard (works over SSH)
- ANSI 256: Color-coded status indicators

See docs/CLI_ANALYSIS.md for implementation details (verified in Ghostty 1.2.3).

---

## Related Resources

**Global User Config**: `~/.claude/CLAUDE.md` - Global conventions and toolchain preferences

**Doppler Patterns**:

- AWS credentials: `~/.claude/skills/credentials/doppler-workflows/AWS_WORKFLOW.md`
- Telegram API: `~/.claude/automation/lychee/docs/DOPPLER_SECRETS.md`

**MLflow Documentation**:

- Official docs: https://mlflow.org/docs/latest/
- CLI reference: https://mlflow.org/docs/latest/cli.html

**GitHub CLI** (gold standard for AI-friendly CLIs):

- 8/8 essential characteristics implemented
- JSON output everywhere with `--json` flag
- Inline filtering with `--jq`
- See docs/CLI_ANALYSIS.md for analysis
