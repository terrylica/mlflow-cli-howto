#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "pandas",
#     "mlflow-cli-agent",
# ]
# ///
"""
Find the best performing model from MLflow crypto_backtest experiment.

Intent: Rank models by Calmar ratio with overfitting detection.
Abstraction: Uses mlflow-cli-agent library for credential management.

SLOs:
- Availability: Reads MLFLOW_ENV for environment selection
- Correctness: Accurate metric extraction and ranking
- Observability: Progress indicators and detailed model comparison
- Maintainability: Uses shared library instead of duplicated code
"""

import json
import os
import sys
from typing import Any, Dict, List

from mlflow_cli_agent import MLflowCLI


def get_run_details(client: MLflowCLI, run_id: str) -> Dict[str, Any]:
    """Get detailed metrics for a specific run."""
    result = client.run_command(["runs", "describe", "--run-id", run_id])
    return json.loads(result.stdout)


def list_runs(client: MLflowCLI, experiment_id: str) -> List[str]:
    """List all run IDs from an experiment."""
    result = client.run_command(["runs", "list", "--experiment-id", experiment_id])
    output = result.stdout

    # Parse table output to extract run IDs (3rd column)
    lines = output.strip().split('\n')
    run_ids = []

    for line in lines[2:]:  # Skip header and separator line
        parts = line.split()
        if len(parts) >= 3:
            run_id = parts[-1]  # Last column is ID
            # Skip separator lines (all dashes)
            if not run_id.replace('-', '').replace(' ', ''):
                continue
            run_ids.append(run_id)

    return run_ids


def analyze_runs(experiment_id: str, max_runs: int = 20, environment: str = None) -> None:
    """Analyze runs and find the best model."""
    print(f"🔍 Analyzing runs from experiment {experiment_id}...")
    print()

    # Initialize MLflow client with environment support
    client = MLflowCLI(environment=environment)

    # Get run IDs
    run_ids = list_runs(client, experiment_id)
    print(f"Found {len(run_ids)} runs. Analyzing top {max_runs}...")
    print()

    # Collect metrics from runs
    results = []

    for i, run_id in enumerate(run_ids[:max_runs], 1):
        print(f"  [{i}/{min(max_runs, len(run_ids))}] Fetching run {run_id[:8]}...", end='\r')

        try:
            run_data = get_run_details(client, run_id)
            metrics = run_data['data']['metrics']
            params = run_data['data']['params']

            # Extract key metrics
            result = {
                'run_id': run_id,
                'run_name': run_data['info'].get('run_name', 'N/A'),
                'calmar_test': metrics.get('calmar_test', 0.0),
                'calmar_val': metrics.get('calmar_val', 0.0),
                'calmar_train': metrics.get('calmar_train', 0.0),
                'sharpe_test': metrics.get('sharpe_test', 0.0),
                'max_dd_test': metrics.get('max_dd_test', 0.0),
                'cr_test': metrics.get('cr_test', 0.0),
                'long_model': params.get('long_model_name', 'N/A'),
                'short_model': params.get('short_model_name', 'N/A'),
                'pred_interval': params.get('pred_interval', 'N/A'),
            }

            # Calculate overfitting gap
            result['overfitting_gap'] = abs(result['calmar_train'] - result['calmar_test'])

            results.append(result)

        except Exception as e:
            print(f"\n  Warning: Could not fetch run {run_id}: {e}")
            continue

    print(f"\n✅ Successfully fetched {len(results)} runs")
    print()

    if not results:
        print("❌ No runs found!")
        return

    # Sort by Calmar test (descending)
    results_sorted = sorted(results, key=lambda x: x['calmar_test'], reverse=True)

    # Find best model (high Calmar, low max_dd, low overfitting)
    print("=" * 100)
    print("🏆 TOP 10 MODELS BY CALMAR RATIO (Test)")
    print("=" * 100)
    print()

    for i, result in enumerate(results_sorted[:10], 1):
        print(f"#{i}")
        print(f"  Run ID: {result['run_id']}")
        print(f"  Name: {result['run_name']}")
        print(f"  Prediction Interval: {result['pred_interval']}")
        print()
        print("  📊 Key Metrics:")
        print(f"    Calmar Ratio (test):    {result['calmar_test']:.4f}  {'🔥' if result['calmar_test'] > 0.02 else ''}")
        print(f"    Sharpe Ratio (test):    {result['sharpe_test']:.4f}")
        print(f"    Max Drawdown (test):    {result['max_dd_test']:.4f}  {'✅' if result['max_dd_test'] < 0.25 else '⚠️'}")
        print(f"    Cumulative Return:      {result['cr_test']:.4f}")
        print()
        print(f"  🧪 Overfitting Analysis:")
        print(f"    Calmar (train):         {result['calmar_train']:.4f}")
        print(f"    Calmar (val):           {result['calmar_val']:.4f}")
        print(f"    Overfitting Gap:        {result['overfitting_gap']:.4f}  {'⚠️ High' if result['overfitting_gap'] > 0.05 else '✅ Low'}")
        print()
        print(f"  📦 Models:")
        print(f"    Long:  {result['long_model']}")
        print(f"    Short: {result['short_model']}")
        print()
        print("-" * 100)
        print()

    # Identify the best overall model
    print()
    print("=" * 100)
    print("🎯 BEST MODEL RECOMMENDATION")
    print("=" * 100)
    print()

    # Filter: Calmar > 0.01, max_dd < 0.30, overfitting_gap < 0.06
    candidates = [
        r for r in results_sorted
        if r['calmar_test'] > 0.01
        and r['max_dd_test'] < 0.30
        and r['overfitting_gap'] < 0.06
    ]

    if candidates:
        best = candidates[0]
        print(f"✨ Best Model: {best['run_name']}")
        print(f"   Run ID: {best['run_id']}")
        print()
        print(f"   Why this model?")
        print(f"   • Calmar ratio (test): {best['calmar_test']:.4f} - Strong risk-adjusted returns")
        print(f"   • Max drawdown: {best['max_dd_test']:.4f} - Acceptable risk")
        print(f"   • Overfitting gap: {best['overfitting_gap']:.4f} - Good generalization")
        print(f"   • Sharpe ratio: {best['sharpe_test']:.4f}")
        print()
        print(f"   Long model:  {best['long_model']}")
        print(f"   Short model: {best['short_model']}")
    else:
        print("⚠️  No models met strict criteria (Calmar > 0.01, Max DD < 0.30, Overfitting < 0.06)")
        print(f"   Showing best by Calmar ratio instead:")
        best = results_sorted[0]
        print(f"   Run ID: {best['run_id']}")
        print(f"   Calmar (test): {best['calmar_test']:.4f}")

    print()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Find best MLflow model by Calmar ratio")
    parser.add_argument("--experiment-id", default="1", help="Experiment ID to analyze")
    parser.add_argument("--max-runs", type=int, default=30, help="Maximum runs to analyze")
    parser.add_argument("--environment", "-e", help="Environment (dev/staging/prod) - uses MLFLOW_ENV if not specified")

    args = parser.parse_args()

    # Read environment from args or MLFLOW_ENV variable
    environment = args.environment or os.getenv("MLFLOW_ENV")

    # Analyze crypto_backtest experiment
    analyze_runs(experiment_id=args.experiment_id, max_runs=args.max_runs, environment=environment)
