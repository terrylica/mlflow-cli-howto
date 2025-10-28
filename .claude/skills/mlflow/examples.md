# MLflow Usage Examples

Concrete workflows for MLflow experiment analysis and model selection.

## Example 1: Discover Experiments

**Scenario**: Find all crypto-related experiments without hardcoded IDs

**Command**:

```bash
cd /Users/terryli/eon/mlflow-cli-howto
uv run mlflow-agent discover --pattern "crypto_.*"
```

**Output**:

```
Discovered 8 experiment(s)

ID   Name
1    crypto_backtest
11   crypto_training
7    crypto_retrain
2    crypto_training_1712160000000
22   crypto_training_1745816767856
26   crypto_training_1748707200000
27   crypto_training_1714530327856
31   crypto_training_1756710000000
```

**Exit Code**: 0 (success)

**Use Case**: Initial exploration, environment migration, dynamic ID resolution

---

## Example 2: Find Best Model by Calmar Ratio

**Scenario**: Select top 5 models from crypto_backtest experiment (ID: 1)

**Command**:

```bash
uv run python scripts/find_best_model.py --experiment-id 1 --max-runs 30
```

**Process**:

1. Lists runs from experiment 1
2. Filters FINISHED runs only
3. Extracts metrics: calmar_test, sharpe_test, max_dd_test, cr_test
4. Ranks by calmar_test (descending)
5. Applies max_dd_test < 0.25 filter
6. Returns top 5 models

**Output**:

```
Top 5 Models by Calmar Ratio:

Rank 1:
  Run ID: 4b6783a1efec4d80a5f923d11a1ca0d9
  Model: 2024_02_16_19_39.long.2h.vp720.ASEB.sonata.fs_ohlcv_size79_v1.test.h5
  Calmar: 0.152
  Sharpe: 1.84
  Max DD: 0.198 (19.8%)
  Cum Return: 0.301 (30.1%)

Rank 2:
  Run ID: a9c3f8d2b1e54f20ac8e7d3f4b6c9a1e
  Model: 2024_03_10_14_22.long.4h.vp1440.ASEB.sonata.fs_ohlcv_size79_v1.test.h5
  Calmar: 0.138
  Sharpe: 1.72
  Max DD: 0.215 (21.5%)
  Cum Return: 0.297 (29.7%)

[...]
```

**Selection Criteria**:

- Primary: Highest calmar_test
- Filter: max_dd_test < 0.25 (25% drawdown limit)
- Status: FINISHED only

---

## Example 3: Detect Overfitting

**Scenario**: Identify models with excessive train/test performance gap

**Command**:

```bash
uv run python scripts/analyze_per_symbol.py --min-calmar 0.02
```

**Process**:

1. Lists runs from crypto_backtest experiment
2. Extracts calmar_train and calmar_test for each run
3. Calculates gap: abs(calmar_train - calmar_test)
4. Flags runs where gap > 0.05 (5% threshold)
5. Groups by symbol (BTC, ETH, SOL, AVAX)

**Output**:

```
Overfitting Analysis (min_calmar=0.02):

Symbol: BTC
  Total runs: 45
  Overfitted: 3 (6.7%)

  Flagged Run: 7f8e9d0a1b2c3d4e5f6a7b8c9d0e1f2a
    calmar_train: 0.180
    calmar_test: 0.095
    Gap: 0.085 ⚠️ (exceeds 0.05 threshold)
    Model: 2024_04_15_10_30.long.2h.vp720.ASEB.sonata.fs_ohlcv_size79_v1.test.h5

Symbol: ETH
  Total runs: 38
  Overfitted: 2 (5.3%)

Symbol: SOL
  Total runs: 22
  Overfitted: 1 (4.5%)

Symbol: AVAX
  Total runs: 18
  Overfitted: 0 (0.0%)

Overall: 6/123 runs flagged (4.9% overfitting rate)
```

**Action**: Review flagged models, adjust regularization, retrain if necessary

---

## Example 4: Get Run Details (JSON)

**Scenario**: Extract complete metadata for specific run

**Command**:

```bash
uv run mlflow-agent describe 4b6783a1efec4d80a5f923d11a1ca0d9
```

**Output** (excerpt):

```json
{
  "info": {
    "run_id": "4b6783a1efec4d80a5f923d11a1ca0d9",
    "experiment_id": "1",
    "status": "FINISHED",
    "start_time": 1708100340000,
    "end_time": 1708103940000,
    "artifact_uri": "file:///mlruns/1/4b6783a1efec4d80a5f923d11a1ca0d9/artifacts"
  },
  "data": {
    "metrics": {
      "calmar_test": 0.152,
      "calmar_train": 0.165,
      "sharpe_test": 1.84,
      "max_dd_test": 0.198,
      "cr_test": 0.301,
      "volatility_test": 0.042,
      "win_rate_test": 0.58
    },
    "params": {
      "model_name": "2024_02_16_19_39.long.2h.vp720.ASEB.sonata.fs_ohlcv_size79_v1.test.h5",
      "target_symbols": "BTC/USDT",
      "pred_interval": "2h",
      "volume_profile": "720",
      "strategy": "ASEB",
      "feature_set": "fs_ohlcv_size79_v1"
    },
    "tags": {
      "mlflow.user": "trader",
      "mlflow.source.type": "LOCAL",
      "stage": "test"
    }
  }
}
```

**Use Case**: Model audit, performance analysis, hyperparameter review

---

## Example 5: List Runs from Experiment

**Scenario**: Browse all runs in crypto_backtest experiment

**Command**:

```bash
uv run mlflow-agent runs 1
```

**Output** (table format):

```
Experiment ID: 1 (crypto_backtest)

Status    Start Time          Run ID                            Duration
FINISHED  2024-10-27 14:30:00 4b6783a1efec4d80a5f923d11a1ca0d9  1h 0m 0s
FINISHED  2024-10-27 13:15:00 a9c3f8d2b1e54f20ac8e7d3f4b6c9a1e  55m 30s
RUNNING   2024-10-27 15:00:00 f3e7d8c9b0a1f2e3d4c5b6a7f8e9d0c1  -
FAILED    2024-10-27 12:00:00 c2b1a0f9e8d7c6b5a4f3e2d1c0b9a8f7  10m 15s
[...]

Total: 123 runs (100 FINISHED, 2 RUNNING, 21 FAILED)
```

**Use Case**: Run status monitoring, experiment overview

---

## Example 6: Per-Symbol Performance Analysis

**Scenario**: Compare model performance across trading symbols

**Command**:

```bash
uv run python scripts/analyze_per_symbol.py --min-calmar 0.02
```

**Process**:

1. Groups runs by target_symbols parameter (BTC, ETH, SOL, AVAX)
2. Calculates average Calmar ratio per symbol
3. Filters models meeting min-calmar threshold
4. Identifies best model per symbol

**Output**:

```
Per-Symbol Performance Analysis:

Symbol: BTC/USDT
  Total runs: 45
  Avg Calmar: 0.089
  Best model: 2024_02_16_19_39.long.2h.vp720.ASEB.sonata.fs_ohlcv_size79_v1.test.h5
  Best Calmar: 0.152
  Runs above threshold (0.02): 42 (93.3%)

Symbol: ETH/USDT
  Total runs: 38
  Avg Calmar: 0.076
  Best model: 2024_03_22_08_15.long.4h.vp1440.ASEB.sonata.fs_ohlcv_size79_v1.test.h5
  Best Calmar: 0.135
  Runs above threshold (0.02): 35 (92.1%)

Symbol: SOL/USDT
  Total runs: 22
  Avg Calmar: 0.065
  Best model: 2024_04_10_16_45.short.2h.vp720.ASEB.sonata.fs_ohlcv_size79_v1.test.h5
  Best Calmar: 0.118
  Runs above threshold (0.02): 20 (90.9%)

Symbol: AVAX/USDT
  Total runs: 18
  Avg Calmar: 0.058
  Best model: 2024_05_01_11_20.long.4h.vp1440.ASEB.sonata.fs_ohlcv_size79_v1.test.h5
  Best Calmar: 0.102
  Runs above threshold (0.02): 17 (94.4%)
```

**Insights**:

- BTC models show highest average Calmar (most stable)
- All symbols have >90% models above production threshold (0.02)
- Consider symbol-specific strategies based on performance differences

---

## Example 7: Environment Switching

**Scenario**: Query different environments (dev/staging/prod)

**Commands**:

```bash
# Development (default)
uv run mlflow-agent experiments

# Staging
MLFLOW_ENV=staging uv run mlflow-agent experiments

# Production
MLFLOW_ENV=prod uv run mlflow-agent experiments
```

**Behavior**:

- Reads environment config from `config/mlflow_config.yaml`
- Loads corresponding Doppler config (dev/staging/prod)
- Constructs tracking URI with environment-specific credentials
- Logs environment to stderr for observability

**Use Case**: Multi-environment deployment, testing before production

---

## Example 8: Bulk Export to CSV

**Scenario**: Export all metrics/params from experiment for offline analysis

**Command**:

```bash
doppler run --project claude-config --config dev -- bash -c \
  'export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT" && \
   uvx mlflow experiments csv --experiment-id 1' > crypto_backtest.csv
```

**Output** (CSV with columns):

```csv
run_id,start_time,end_time,status,calmar_test,calmar_train,sharpe_test,max_dd_test,cr_test,model_name,target_symbols,pred_interval,...
4b6783a1efec4d80a5f923d11a1ca0d9,2024-10-27 14:30:00,2024-10-27 15:30:00,FINISHED,0.152,0.165,1.84,0.198,0.301,2024_02_16_19_39.long.2h.vp720.ASEB.sonata.fs_ohlcv_size79_v1.test.h5,BTC/USDT,2h,...
[...]
```

**Use Case**: Data science analysis, Excel/Pandas integration, reporting

---

## Example 9: Quick Start Validation

**Scenario**: New team member verifies MLflow access (15-minute onboarding)

**Commands** (from `docs/ONBOARDING.md`):

```bash
# Step 1: Verify installation (3 min)
cd /Users/terryli/eon/mlflow-cli-howto
uv sync
uv run mlflow-agent --version
# Expected: mlflow-agent, version 0.1.0

# Step 2: Verify Doppler access (2 min)
doppler secrets --project claude-config --config dev
# Expected: MLFLOW_HOST, MLFLOW_PORT, MLFLOW_USERNAME, MLFLOW_PASSWORD

# Step 3: Test MLflow access (2 min)
uv run mlflow-agent experiments
# Expected: 14 experiments including crypto_backtest, crypto_training

# Step 4: Learn core commands (5 min)
uv run mlflow-agent discover --pattern "crypto_.*"
uv run mlflow-agent runs 1
uv run mlflow-agent describe <run_id>

# Step 5: Run analysis scripts (3 min)
uv run python scripts/find_best_model.py
uv run python scripts/analyze_per_symbol.py --min-calmar 0.02
```

**Success Criteria**:

- All commands execute without errors
- Experiments visible (14+)
- Discovery returns matching experiments
- Analysis scripts produce ranked models

**Total Time**: 15 minutes (down from 2 hours without skill)

---

## Example 10: Troubleshooting

### Error: "Config file not found"

**Cause**: Running from wrong directory

**Fix**:

```bash
cd /Users/terryli/eon/mlflow-cli-howto
uv run mlflow-agent experiments
```

### Error: "Missing required Doppler secrets"

**Cause**: Doppler not configured or wrong project

**Fix**:

```bash
doppler secrets --project claude-config --config dev
# Verify MLFLOW_* secrets exist

# If missing, run setup script
./scripts/validation/setup_mlflow_doppler.sh
```

### Error: "Environment 'staging' not found"

**Cause**: Staging Doppler config not created yet

**Fix**: See `docs/MULTI_ENVIRONMENT_SETUP.md` for staging setup instructions

### Error: "No experiments matching pattern"

**Cause**: Pattern does not match any experiment names

**Fix**:

```bash
# List all experiments first
uv run mlflow-agent experiments

# Then refine pattern
uv run mlflow-agent discover --pattern "backtest.*"
```

**Exit Code**: 1 (fail-fast behavior, no silent failures)

---

## Common Patterns Summary

**Pattern 1: Best Model Selection**

1. Discover experiment → `uv run mlflow-agent discover --pattern "crypto_.*"`
2. Run analysis → `uv run python scripts/find_best_model.py --experiment-id <id>`
3. Review top 5 models by Calmar ratio
4. Verify max drawdown < 25%

**Pattern 2: Overfitting Detection**

1. Run per-symbol analysis → `uv run python scripts/analyze_per_symbol.py`
2. Identify runs with train/test gap > 0.05
3. Review flagged models
4. Retrain with adjusted regularization if needed

**Pattern 3: Production Deployment**

1. Discover experiment → Filter by latest
2. Select best model (Calmar > 0.02, max DD < 0.25)
3. Verify no overfitting (gap < 0.05)
4. Deploy to production tracking server (MLFLOW_ENV=prod)

**Pattern 4: Research Exploration**

1. List experiments → `uv run mlflow-agent experiments`
2. Browse runs → `uv run mlflow-agent runs <experiment_id>`
3. Deep dive → `uv run mlflow-agent describe <run_id>`
4. Export data → `mlflow experiments csv` for offline analysis
