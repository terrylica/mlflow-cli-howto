# MLflow Instance Summary

**Instance**: http://mlflow.eonlabs.com:5000
**Access**: ✅ Verified (via Doppler credentials)
**Date**: 2025-10-27
**Status**: OPERATIONAL - Read-only access confirmed

---

## Quick Facts

- **Total Experiments**: 14+
- **Primary Use Case**: Crypto trading model training, backtesting, and evaluation
- **Key Metrics**: Calmar ratio, Sharpe ratio, Max Drawdown
- **Model Types**: TensorFlow/Keras models for BTC, ETH, SOL, AVAX trading
- **Infrastructure**: AWS EC2 with NVIDIA A10G GPUs

---

## Available Experiments

| ID  | Name                          | Purpose                         | Artifact Location    |
| --- | ----------------------------- | ------------------------------- | -------------------- |
| 0   | Default                       | Default experiment              | mlflow-artifacts:/0  |
| 1   | crypto_backtest               | Backtest runs for crypto models | mlflow-artifacts:/1  |
| 11  | crypto_training               | Main crypto model training      | mlflow-artifacts:/11 |
| 2   | crypto_training_1712160000000 | Time-stamped training run       | mlflow-artifacts:/2  |
| 22  | crypto_training_1745816767856 | Time-stamped training run       | mlflow-artifacts:/22 |
| 26  | crypto_training_1748707200000 | Time-stamped training run       | mlflow-artifacts:/26 |
| 27  | crypto_training_1714530327856 | Time-stamped training run       | mlflow-artifacts:/27 |
| 29  | backtest                      | General backtest experiments    | mlflow-artifacts:/29 |
| 3   | commodity_training            | Commodity trading models        | mlflow-artifacts:/3  |
| 30  | model_refresh                 | Model refresh/retraining        | mlflow-artifacts:/30 |
| 31  | crypto_training_1756710000000 | Time-stamped training run       | mlflow-artifacts:/31 |
| 4   | touchstone_service            | Touchstone service integration  | mlflow-artifacts:/4  |
| 7   | crypto_retrain                | Crypto model retraining         | mlflow-artifacts:/7  |
| 9   | xgbc_capital_allocation       | Capital allocation models       | mlflow-artifacts:/9  |

---

## Example Run Details

**Run ID**: `4b6783a1efec4d80a5f923d11a1ca0d9`
**Experiment**: crypto_backtest (ID: 1)
**Date**: 2024-02-16
**Status**: FINISHED

### Trading Performance Metrics

**Training Set:**

- Calmar Ratio: 0.114
- Sharpe Ratio: 0.661
- Max Drawdown: 24.8%
- CR Train: 1.765e+185 (likely overflow/error metric)

**Validation Set:**

- Calmar Ratio: 0.024
- Sharpe Ratio: 0.187
- Max Drawdown: 24.9%
- CR Val: 68.6

**Test Set:**

- Calmar Ratio: 0.039
- Sharpe Ratio: 0.236
- Max Drawdown: 16.8%
- CR Test: 2.17

### Model Parameters

```json
{
  "long_model_name": "2024_02_16_19_39.long.2h.vp720.ASEB.sonata.fs_ohlcv_size79_v1.test.h5",
  "short_model_name": "2024_02_16_20_26.short.2h.vp720.ASEB.sonata.fs_ohlcv_size79_v1.test.h5",
  "target_symbols": "{'binance': ['BTC', 'ETH', 'SOL', 'AVAX']}",
  "pred_interval": "2h",
  "model_type": "tensorflow",
  "container_host_name": "training-DeepTrade0",
  "runner_id": "0, NVIDIA A10G, ec2c2241-ce85-0a82-91c2-d00ab54b77a3"
}
```

### Run Metadata

- **User**: root
- **Source**: `/el-nigma/src/continuous_training.py`
- **Git Commit**: d174a87cfd96f3642fcd76d14f1c0e4e837e5de7
- **Run Name**: backtest
- **Duration**: ~6 seconds (1708119345796 → 1708119351779)

---

## Key Insights for AI Agent Integration

### 1. Read-Only Commands That Work

✅ **List experiments**:

```bash
doppler run --project claude-config --config dev -- bash -c \
  'export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT" && \
   uvx mlflow experiments search'
```

✅ **List runs in experiment**:

```bash
doppler run --project claude-config --config dev -- bash -c \
  'export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT" && \
   uvx mlflow runs list --experiment-id 1'
```

✅ **Get run details** (returns JSON):

```bash
doppler run --project claude-config --config dev -- bash -c \
  'export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT" && \
   uvx mlflow runs describe --run-id <run_id>'
```

### 2. Useful Metrics for Model Selection

**Performance Metrics** (higher is better):

- `calmar_test` - Risk-adjusted return (Calmar ratio)
- `sharpe_test` - Risk-adjusted return (Sharpe ratio)
- `cr_test` - Cumulative return

**Risk Metrics** (lower is better):

- `max_dd_test` - Maximum drawdown percentage

**Best Model Selection Logic**:

1. Filter runs by experiment (e.g., crypto_backtest)
2. Sort by `calmar_test` DESC (highest risk-adjusted return)
3. Filter where `max_dd_test` < 0.25 (max 25% drawdown)
4. Select top performer

### 3. Common Queries for AI Agents

**Q: What's the best performing crypto model?**

- Search crypto_backtest experiments
- Extract calmar_test metrics
- Rank by performance
- Return model_name parameters

**Q: Which models are overfitting?**

- Compare calmar_train vs calmar_test
- Large gap = overfitting
- Flag models where diff > 0.05

**Q: What symbols are covered?**

- Extract target_symbols from parameters
- Deduplicate across runs
- Current: BTC, ETH, SOL, AVAX

**Q: What's the prediction interval?**

- Extract pred_interval parameter
- Current: 2h (2-hour predictions)

### 4. Model Naming Convention

Format: `YYYY_MM_DD_HH_MM.{long|short}.{interval}.vp{volume}.{strategy}.{source}.{features}.{stage}.h5`

Example breakdown:

- `2024_02_16_19_39` - Timestamp
- `long` - Trading direction (long/short)
- `2h` - Prediction interval
- `vp720` - Volume profile parameter
- `ASEB` - Strategy name
- `sonata` - Source system
- `fs_ohlcv_size79_v1` - Feature set (OHLCV, 79 features, version 1)
- `test` - Stage (test/train/prod)
- `.h5` - Keras/TensorFlow model format

### 5. Automation Opportunities

**Automatic Model Selection**:

- Query runs daily
- Select best model by Calmar ratio
- Extract model_name
- Update production config

**Performance Monitoring**:

- Track Sharpe/Calmar over time
- Alert if max_dd > threshold
- Compare train/val/test metrics

**Model Comparison**:

- Compare long vs short models
- Compare different prediction intervals
- Compare different feature sets

---

## Access Patterns

### Helper Functions (Add to ~/.zshrc)

```bash
# Set MLflow environment from Doppler
mlflow_env() {
    local project="${1:-claude-config}"
    local config="${2:-dev}"
    eval $(doppler secrets download --project "$project" --config "$config" --format env-no-quotes --no-file | \
           grep -E "^(MLFLOW_HOST|MLFLOW_PORT|MLFLOW_USERNAME|MLFLOW_PASSWORD)=")
    export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT"
    echo "✅ MLflow environment set: $MLFLOW_TRACKING_URI (credentials hidden)"
}

# Run MLflow command with credentials
mlflow_run() {
    doppler run --project claude-config --config dev -- bash -c \
      "export MLFLOW_TRACKING_URI=\"http://\$MLFLOW_USERNAME:\$MLFLOW_PASSWORD@\$MLFLOW_HOST:\$MLFLOW_PORT\" && uvx mlflow $*"
}

# Quick run lookup
mlflow_describe() {
    mlflow_run runs describe --run-id "$1"
}

# List recent runs in experiment
mlflow_recent() {
    local exp_id="${1:-1}"
    mlflow_run runs list --experiment-id "$exp_id"
}
```

### Usage Examples

```bash
# Setup (one-time per session)
mlflow_env

# List experiments
mlflow_run experiments search

# List recent backtest runs
mlflow_recent 1

# Get run details
mlflow_describe 4b6783a1efec4d80a5f923d11a1ca0d9

# Find best model by Calmar ratio
mlflow_run runs list --experiment-id 1 | grep -A5 "calmar_test"
```

---

## Next Steps for AI Agent

### Immediate Tasks

1. ✅ **Credentials verified** - Doppler integration working
2. ✅ **Read-only access confirmed** - Can query experiments/runs
3. ✅ **Data structure understood** - Know what metrics/params available
4. 🔄 **Create helper script** - Python wrapper for common queries
5. ⏳ **Implement model selection** - Auto-select best performing model
6. ⏳ **Create monitoring dashboard** - Track performance over time

### Python Wrapper Recommendations

Create `/Users/terryli/eon/mlflow-cli-howto/mlflow_agent.py`:

```python
#!/usr/bin/env python3
"""MLflow AI Agent - Automated model analysis and selection"""

import subprocess
import json
from typing import Dict, List, Optional
from dataclasses import dataclass

@dataclass
class ModelRun:
    run_id: str
    calmar_test: float
    sharpe_test: float
    max_dd_test: float
    model_name: str

    @property
    def risk_score(self) -> float:
        """Lower is better - combines performance and risk"""
        return (1.0 / (self.calmar_test + 0.01)) * self.max_dd_test

class MLflowAgent:
    def __init__(self):
        self.tracking_uri = self._get_tracking_uri()

    def _get_tracking_uri(self) -> str:
        """Construct tracking URI from Doppler secrets"""
        # Implementation using doppler CLI
        pass

    def get_best_model(self, experiment_id: str, metric: str = 'calmar_test') -> ModelRun:
        """Find best performing model in experiment"""
        # Implementation
        pass

    def monitor_overfitting(self, experiment_id: str) -> List[str]:
        """Detect overfitting models"""
        # Compare train vs test metrics
        pass

    def compare_models(self, run_ids: List[str]) -> Dict:
        """Compare multiple models side-by-side"""
        # Implementation
        pass
```

### Monitoring Automation

Create `/Users/terryli/eon/mlflow-cli-howto/monitor_models.sh`:

```bash
#!/bin/bash
# Daily model monitoring
# Run via cron: 0 9 * * * ~/eon/mlflow-cli-howto/monitor_models.sh

source ~/.zshrc
mlflow_env

# Get best model from last 24h
BEST_RUN=$(mlflow_run runs list --experiment-id 1 | head -5 | tail -1)
echo "Best model today: $BEST_RUN"

# Check for overfitting
# Implementation...
```

---

## Related Documentation

- **Quick Start**: `/Users/terryli/eon/mlflow-cli-howto/DOPPLER_QUICK_START.md `
- **Executive Summary**: `/Users/terryli/eon/mlflow-cli-howto/EXECUTIVE_SUMMARY.md `
- **Full Research**: `/Users/terryli/eon/mlflow-cli-howto/FINAL_REPORT.md `
- **AI Integration Examples**: `/Users/terryli/eon/mlflow-cli-howto/AI_AGENT_INTEGRATION_EXAMPLES.py `

---

**Last Updated**: 2025-10-27
