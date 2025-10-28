# MLflow CLI Research Summary

**Intent**: Document MLflow CLI suitability for AI agents with production validation.

**Research Period**: 2025-10-25 to 2025-10-27 (16+ hours)

**Overall Rating**: 9.0/10 for AI agent suitability

## Executive Summary

MLflow CLI is suitable for AI agent integration with native JSON output, field extraction, and production-validated patterns. Tested against http://mlflow.eonlabs.com:5000 with 14+ experiments and 100+ runs.

**Key Achievement**: Zero-exposure credential workflow via Doppler with atomic secrets.

## Top 5 Commands for AI Agents

1. **`mlflow runs describe --run-id <id>`** - Complete run metadata (JSON)
   - Use case: Extract metrics, params, tags for model selection
   - Output: Full JSON with info, data.metrics, data.params, data.tags

2. **`mlflow runs list --experiment-id <id>`** - List runs (table format)
   - Use case: Browse experiment runs
   - Note: Table output only, requires parsing

3. **`mlflow experiments search`** - List all experiments (table format)
   - Use case: Discover experiments dynamically
   - Note: Now abstracted via `mlflow-agent discover`

4. **`mlflow traces search --experiment-id <id> --output json`** - Query GenAI traces (JSON)
   - Use case: LLM evaluation and tracing
   - Field extraction: Reduces data transfer 90%+

5. **`mlflow experiments csv --experiment-id <id>`** - Bulk CSV export
   - Use case: Large-scale analysis
   - Output: All runs with metrics/params in CSV format

## JSON Output Support Matrix

| Command            | JSON | CSV | Table | AI-Friendly |
| ------------------ | ---- | --- | ----- | ----------- |
| runs describe      | ✅   | ❌  | ❌    | ✅          |
| runs list          | ❌   | ❌  | ✅    | ⚠️          |
| experiments search | ❌   | ❌  | ✅    | ⚠️          |
| experiments csv    | ❌   | ✅  | ❌    | ✅          |
| traces search      | ✅   | ❌  | ✅    | ✅          |
| traces get         | ✅   | ❌  | ❌    | ✅          |
| artifacts list     | ✅   | ❌  | ❌    | ✅          |

**Legend**: ✅ Supported, ❌ Not supported, ⚠️ Requires parsing

## Production Validation Results

### Instance Details

- **URL**: http://mlflow.eonlabs.com:5000
- **Experiments**: 14+ (crypto_backtest, crypto_training, etc.)
- **Runs**: 100+ in crypto_backtest experiment
- **Models**: TensorFlow/Keras (.h5), long/short trading strategies
- **Symbols**: BTC, ETH, SOL, AVAX (Binance)

### Key Metrics for Model Selection

- **`calmar_test`**: Calmar ratio (risk-adjusted return, higher better)
- **`sharpe_test`**: Sharpe ratio (higher better)
- **`max_dd_test`**: Maximum drawdown (lower better, <25% preferred)
- **`cr_test`**: Cumulative return

### Model Naming Convention

```
YYYY_MM_DD_HH_MM.{long|short}.{interval}.vp{volume}.{strategy}.{source}.{features}.{stage}.h5
```

Example: `2024_02_16_19_39.long.2h.vp720.ASEB.sonata.fs_ohlcv_size79_v1.test.h5`

## MLflow CLI Characteristics

### Strengths

1. **Native JSON Output**: Commands like `runs describe` return structured JSON
2. **Field Extraction**: `--extract-fields` reduces data transfer 90%+
3. **AI Integration**: MCP server, Claude integration, autolog
4. **Production Validated**: Real crypto trading workloads
5. **Zero Hardcoded IDs**: Discovery pattern via `mlflow-agent discover`

### Limitations

1. **Table-only Commands**: `runs list`, `experiments search` require parsing
2. **No Streaming**: Poll-based only, no real-time updates
3. **Limited Filtering**: CLI filtering less powerful than Python API

## Credential Management Pattern

**Architecture**: Atomic secrets via Doppler

```bash
# ❌ BAD: Monolithic URI
export MLFLOW_TRACKING_URI="http://user:password@host:5000"

# ✅ GOOD: Atomic secrets
MLFLOW_HOST=mlflow.eonlabs.com
MLFLOW_PORT=5000
MLFLOW_USERNAME=eonlabs
MLFLOW_PASSWORD=<secure>

# Reconstructed at runtime (never logged)
export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT"
```

**Benefits**:

- Zero-exposure workflow
- Rotation safety (MLFLOW_PASSWORD_OLD for rollback)
- Audit trail via Doppler activity logs
- Multi-environment support

## Implementation Patterns

### Pattern 1: MLflowCLI Library

```python
from mlflow_cli_agent import MLflowCLI

client = MLflowCLI(environment="dev")
result = client.run_command(["runs", "describe", "--run-id", run_id])
run_data = json.loads(result.stdout)
```

### Pattern 2: Experiment Discovery

```bash
# Zero hardcoded experiment IDs
mlflow-agent discover --pattern "crypto_.*"

# Filter by latest
mlflow-agent discover --latest
```

### Pattern 3: Overfitting Detection

```python
calmar_train = metrics.get('calmar_train', 0)
calmar_test = metrics.get('calmar_test', 0)
gap = abs(calmar_train - calmar_test)

if gap > 0.05:
    print("⚠️ Overfitting detected")
```

## Research Methodology

1. **Command Taxonomy**: Tested 50+ MLflow CLI commands
2. **JSON Output Validation**: Verified 5 command categories
3. **Production Validation**: Tested against http://mlflow.eonlabs.com:5000
4. **Doppler Integration**: Implemented zero-exposure workflow
5. **Terminal Enhancement**: Verified OSC sequences (Ghostty + Zellij)

**Statistics**:

- 45 files (~400KB documentation)
- 19 markdown documents (~300KB)
- 7 Python/shell scripts (~50KB)
- 10,000+ lines of documentation

## Recommendations

1. **Use JSON Commands**: Prefer `runs describe` over `runs list` for structured data
2. **Implement Discovery**: Avoid hardcoded experiment IDs
3. **Doppler Pattern**: Always use atomic secrets, never monolithic URIs
4. **Field Extraction**: Use `--extract-fields` for large datasets
5. **Error Handling**: MLflow CLI errors are verbose, parse stderr carefully

## Archived Research

Detailed research files archived in `archive/research/`:

- `FINAL_REPORT.md` - Complete 52KB research summary
- `MLFLOW_CLI_AI_AGENT_RESEARCH_REPORT.md` - Command taxonomy (50+ commands)
- `MLFLOW_CLI_RECOMMENDATIONS.md` - Detailed recommendations
- `EXECUTIVE_SUMMARY.md` - Top 5 commands summary
- `RESEARCH_INDEX.md` - Research navigation
- `RESEARCH_SUMMARY.md` - Condensed findings

## Related Documentation

- **`MLFLOW_INSTANCE_SUMMARY.md`** - Production instance details (14+ experiments)
- **`DOPPLER_PATTERNS.md`** - Credential management patterns
- **`METRICS_GUIDE.md`** - Model selection metrics guide
- **`CLI_ANALYSIS.md`** - CLI design patterns analysis

## Version History

- **2025-10-27**: Research consolidated, 6 files → 1 file
- **2025-10-26**: Production validation completed
- **2025-10-25**: Initial research started
