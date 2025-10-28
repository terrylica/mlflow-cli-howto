# Model Selection Metrics Guide

**Intent**: Guide for selecting trading models based on MLflow metrics.

## Key Metrics

### Calmar Ratio (`calmar_test`)

**Definition**: Risk-adjusted return (annualized return / maximum drawdown)

**Interpretation**:

- **> 0.02**: Good risk-adjusted performance
- **> 0.03**: Excellent performance
- **< 0.01**: Poor performance

**Use case**: Primary metric for model ranking

### Sharpe Ratio (`sharpe_test`)

**Definition**: Risk-adjusted return (excess return / volatility)

**Interpretation**:

- **> 1.0**: Acceptable
- **> 2.0**: Good
- **> 3.0**: Excellent

**Use case**: Secondary metric, volatility-adjusted returns

### Maximum Drawdown (`max_dd_test`)

**Definition**: Largest peak-to-trough decline

**Interpretation**:

- **< 15%**: Low risk
- **< 25%**: Acceptable risk
- **> 30%**: High risk

**Use case**: Risk constraint for model selection

### Cumulative Return (`cr_test`)

**Definition**: Total return over backtest period

**Interpretation**: Absolute performance without risk adjustment

**Use case**: Raw return comparison

## Model Selection Criteria

### Recommended Filters

```python
# Good model criteria
calmar_test > 0.02
max_dd_test < 0.25
sharpe_test > 0.15
overfitting_gap < 0.05
```

### Overfitting Detection

```python
calmar_train = metrics['calmar_train']
calmar_test = metrics['calmar_test']
gap = abs(calmar_train - calmar_test)

if gap > 0.05:
    print("⚠️ Overfitting detected")
```

**Interpretation**:

- **< 0.03**: Low overfitting
- **< 0.05**: Acceptable
- **> 0.05**: High overfitting (reject model)

## Per-Symbol Metrics

Trading models are evaluated per symbol (BTC, ETH, SOL, AVAX):

```
sharpe_prod_BTC/USDT
sharpe_new_BTC/USDT
max_drawdown_prod_BTC/USDT
max_drawdown_new_BTC/USDT
volatility_prod_BTC/USDT
```

**Use case**: Identify best-performing symbol for each model

## Model Naming Convention

```
YYYY_MM_DD_HH_MM.{long|short}.{interval}.vp{volume}.{strategy}.{source}.{features}.{stage}.h5
```

**Components**:

- **Timestamp**: Training date/time
- **Direction**: `long` or `short` position
- **Interval**: Prediction interval (1h, 2h, 4h)
- **Volume**: Volume profile parameter (vp720, vp1440)
- **Strategy**: Trading strategy (ASEB, etc.)
- **Source**: Data source (sonata, etc.)
- **Features**: Feature set (fs_ohlcv_size79_v1)
- **Stage**: test/train/prod

## Example: Finding Best Model

```bash
# Find models with high Calmar, low drawdown
uv run python find_best_model.py --experiment-id 1 --max-runs 30
```

**Output**:

```
✨ Best Model: run_xxx
   Calmar ratio (test): 0.0245 - Strong risk-adjusted returns
   Max drawdown: 0.18 - Acceptable risk
   Overfitting gap: 0.03 - Good generalization
   Sharpe ratio: 2.15
```

## Metrics by Stage

### Training Metrics

- `calmar_train`: Training set Calmar ratio
- `sharpe_train`: Training set Sharpe ratio
- Use: Detect overfitting via train/test gap

### Validation Metrics

- `calmar_val`: Validation set Calmar ratio
- `sharpe_val`: Validation set Sharpe ratio
- Use: Early stopping, hyperparameter tuning

### Test Metrics

- `calmar_test`: Test set Calmar ratio (PRIMARY)
- `sharpe_test`: Test set Sharpe ratio
- `max_dd_test`: Test set maximum drawdown
- `cr_test`: Test set cumulative return
- Use: Final model evaluation and selection

## Production Instance Metrics

**Instance**: http://mlflow.eonlabs.com:5000
**Experiment**: crypto_backtest (ID: 1)
**Runs**: 100+ backtest runs
**Symbols**: BTC, ETH, SOL, AVAX

### Typical Ranges

- Calmar: 0.01 to 0.04
- Sharpe: 0.5 to 3.5
- Max DD: 0.10 to 0.35
- CR: -0.5 to 2.0

## Related Documentation

- **`MLFLOW_INSTANCE_SUMMARY.md`** - Production instance details
- **`RESEARCH.md`** - Metrics validation and analysis
- **`find_best_model.py`** - Automated model selection script
- **`analyze_per_symbol.py`** - Per-symbol performance analysis
