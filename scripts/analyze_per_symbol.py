#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "pandas",
#     "mlflow-cli-agent",
# ]
# ///
"""
MLflow CLI Filtering & Per-Symbol Performance Analysis

Intent: Demonstrate filtering and per-symbol analysis using MLflow CLI.
Abstraction: Uses mlflow-cli-agent library for credential management.

SLOs:
- Availability: Reads MLFLOW_ENV for environment selection
- Correctness: Filters run data accurately
- Observability: Progress indicators for filtering operations
- Maintainability: Uses shared library instead of duplicated code
"""

import json
import os
import sys
from typing import Any, Dict, List, Optional
import argparse

from mlflow_cli_agent import MLflowCLI


class MLflowFilter:
    """
    MLflow CLI filtering wrapper.

    Intent: Filter MLflow runs by metrics, params, and tags.
    Abstraction: Hide MLflow CLI details, expose filtering operations.
    """

    def __init__(self, experiment_id: str, environment: Optional[str] = None):
        self.experiment_id = experiment_id
        self.client = MLflowCLI(environment=environment)

    def run_command(self, args: List[str]) -> str:
        """Execute MLflow CLI command via library."""
        result = self.client.run_command(args)
        return result.stdout

    def get_run_details(self, run_id: str) -> Dict[str, Any]:
        """Get detailed metrics for a specific run."""
        output = self.run_command(["runs", "describe", "--run-id", run_id])
        return json.loads(output)

    def list_runs(self, filter_expr: Optional[str] = None, max_results: int = 100) -> List[str]:
        """
        List runs with optional filtering.

        Filter syntax (similar to web UI):
        - metrics.calmar_test > 0.02
        - params.pred_interval = '1h'
        - tags.mlflow.runName LIKE 'backtest%'
        - attributes.status = 'FINISHED'

        Combine with AND/OR:
        - metrics.calmar_test > 0.02 AND metrics.max_dd_test < 0.25
        """
        args = ["runs", "list", "--experiment-id", self.experiment_id]

        # Note: MLflow CLI filter support is limited
        # For complex filtering, we'll fetch all runs and filter in Python
        output = self.run_command(args)

        lines = output.strip().split('\n')
        run_ids = []

        for line in lines[2:]:  # Skip header and separator
            parts = line.split()
            if len(parts) >= 3:
                run_id = parts[-1]
                if not run_id.replace('-', '').replace(' ', ''):
                    continue
                run_ids.append(run_id)

        return run_ids[:max_results]

    def filter_runs_by_metrics(
        self,
        min_calmar: Optional[float] = None,
        max_drawdown: Optional[float] = None,
        min_sharpe: Optional[float] = None,
        pred_interval: Optional[str] = None,
        max_runs: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Filter runs by custom criteria (Python-side filtering).

        This is more flexible than CLI filtering and allows complex logic.
        """
        print(f"Fetching up to {max_runs} runs for filtering...")
        run_ids = self.list_runs(max_results=max_runs)

        filtered_runs = []

        for i, run_id in enumerate(run_ids, 1):
            print(f"  [{i}/{len(run_ids)}] Filtering {run_id[:8]}...", end='\r')

            try:
                run_data = self.get_run_details(run_id)
                metrics = run_data['data']['metrics']
                params = run_data['data']['params']

                # Apply filters
                if min_calmar and metrics.get('calmar_test', 0) < min_calmar:
                    continue

                if max_drawdown and metrics.get('max_dd_test', 1.0) > max_drawdown:
                    continue

                if min_sharpe and metrics.get('sharpe_test', 0) < min_sharpe:
                    continue

                if pred_interval and params.get('pred_interval') != pred_interval:
                    continue

                # Passed all filters
                filtered_runs.append(run_data)

            except Exception as e:
                print(f"\n  Warning: Could not fetch run {run_id}: {e}")
                continue

        print(f"\n✅ Found {len(filtered_runs)} runs matching criteria\n")
        return filtered_runs


def analyze_per_symbol(run_data: Dict[str, Any]) -> Dict[str, Dict[str, float]]:
    """Extract per-symbol metrics from a run."""
    metrics = run_data['data']['metrics']

    symbols = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', 'AVAX/USDT']
    symbol_metrics = {}

    for symbol in symbols:
        symbol_metrics[symbol] = {
            'sharpe_prod': metrics.get(f'sharpe_prod_{symbol}', None),
            'sharpe_portfolio': metrics.get(f'sharpe_portfolio_{symbol}', None),
            'sharpe_new': metrics.get(f'sharpe_new_{symbol}', None),
            'max_dd_prod': metrics.get(f'max_drawdown_prod_{symbol}', None),
            'max_dd_portfolio': metrics.get(f'max_drawdown_portfolio_{symbol}', None),
            'max_dd_new': metrics.get(f'max_drawdown_new_{symbol}', None),
            'volatility_prod': metrics.get(f'volatility_prod_{symbol}', None),
            'volatility_portfolio': metrics.get(f'volatility_portfolio_{symbol}', None),
        }

    return symbol_metrics


def print_per_symbol_analysis(runs: List[Dict[str, Any]], top_n: int = 5):
    """Print per-symbol performance analysis."""
    print("=" * 100)
    print(f"PER-SYMBOL PERFORMANCE ANALYSIS (Top {top_n} Runs)")
    print("=" * 100)
    print()

    for i, run in enumerate(runs[:top_n], 1):
        info = run['info']
        metrics = run['data']['metrics']
        params = run['data']['params']

        print(f"#{i} Run: {info['run_name']}")
        print(f"   ID: {info['run_id']}")
        print(f"   Overall Calmar (test): {metrics.get('calmar_test', 0):.4f}")
        print(f"   Prediction Interval: {params.get('pred_interval', 'N/A')}")
        print()

        symbol_data = analyze_per_symbol(run)

        # Print table header
        print(f"   {'Symbol':<12} {'Sharpe (prod)':<15} {'Sharpe (new)':<15} {'Max DD (prod)':<15} {'Max DD (new)':<15}")
        print(f"   {'-'*12} {'-'*15} {'-'*15} {'-'*15} {'-'*15}")

        # Print each symbol's metrics
        for symbol, data in symbol_data.items():
            sharpe_prod = f"{data['sharpe_prod']:.3f}" if data['sharpe_prod'] is not None else "N/A"
            sharpe_new = f"{data['sharpe_new']:.3f}" if data['sharpe_new'] is not None else "N/A"
            max_dd_prod = f"{data['max_dd_prod']:.3f}" if data['max_dd_prod'] is not None else "N/A"
            max_dd_new = f"{data['max_dd_new']:.3f}" if data['max_dd_new'] is not None else "N/A"

            # Color coding
            sharpe_indicator = "🔥" if data['sharpe_new'] and data['sharpe_new'] > 3.0 else ""
            dd_indicator = "✅" if data['max_dd_new'] and abs(data['max_dd_new']) < 0.15 else ""

            print(f"   {symbol:<12} {sharpe_prod:<15} {sharpe_new:<13} {sharpe_indicator:<2} {max_dd_prod:<15} {max_dd_new:<13} {dd_indicator:<2}")

        print()
        print("-" * 100)
        print()


def print_best_symbol_per_run(runs: List[Dict[str, Any]]):
    """Identify which symbol performs best in each run."""
    print("=" * 100)
    print("BEST PERFORMING SYMBOL PER RUN")
    print("=" * 100)
    print()

    for run in runs:
        info = run['info']
        symbol_data = analyze_per_symbol(run)

        # Find symbol with highest Sharpe ratio
        best_symbol = None
        best_sharpe = -999

        for symbol, data in symbol_data.items():
            sharpe = data.get('sharpe_new') or data.get('sharpe_portfolio') or data.get('sharpe_prod')
            if sharpe and sharpe > best_sharpe:
                best_sharpe = sharpe
                best_symbol = symbol

        print(f"Run {info['run_id'][:8]}: {best_symbol:<12} (Sharpe: {best_sharpe:.3f})")

    print()


def print_filter_examples():
    """Print examples of filtering capabilities."""
    print("=" * 100)
    print("MLFLOW CLI FILTERING EXAMPLES")
    print("=" * 100)
    print()

    examples = [
        {
            "description": "Find runs with Calmar ratio > 0.02",
            "python": "filter_runs_by_metrics(min_calmar=0.02)",
            "note": "CLI filtering is limited - Python filtering is more flexible"
        },
        {
            "description": "Find low-risk models (max drawdown < 20%)",
            "python": "filter_runs_by_metrics(max_drawdown=0.20)",
            "note": "Filters on max_dd_test metric"
        },
        {
            "description": "Find 1h prediction interval models only",
            "python": "filter_runs_by_metrics(pred_interval='1h')",
            "note": "Filters on pred_interval parameter"
        },
        {
            "description": "Combine multiple filters",
            "python": "filter_runs_by_metrics(min_calmar=0.02, max_drawdown=0.25, min_sharpe=0.15)",
            "note": "AND logic across all criteria"
        },
    ]

    for ex in examples:
        print(f"📌 {ex['description']}")
        print(f"   Python: {ex['python']}")
        print(f"   Note: {ex['note']}")
        print()

    print("-" * 100)
    print()


def main():
    parser = argparse.ArgumentParser(description="MLflow per-symbol analysis with filtering")
    parser.add_argument("--experiment-id", default="1", help="Experiment ID to analyze")
    parser.add_argument("--environment", "-e", help="Environment (dev/staging/prod) - uses MLFLOW_ENV if not specified")
    parser.add_argument("--min-calmar", type=float, help="Minimum Calmar ratio (e.g., 0.02)")
    parser.add_argument("--max-drawdown", type=float, help="Maximum drawdown (e.g., 0.25)")
    parser.add_argument("--min-sharpe", type=float, help="Minimum Sharpe ratio (e.g., 0.15)")
    parser.add_argument("--pred-interval", help="Prediction interval (e.g., '1h', '2h')")
    parser.add_argument("--top-n", type=int, default=5, help="Number of top runs to analyze")
    parser.add_argument("--max-runs", type=int, default=30, help="Maximum runs to fetch")
    parser.add_argument("--show-examples", action="store_true", help="Show filtering examples only")

    args = parser.parse_args()

    if args.show_examples:
        print_filter_examples()
        return

    # Read environment from args or MLFLOW_ENV variable
    environment = args.environment or os.getenv("MLFLOW_ENV")
    filter_obj = MLflowFilter(experiment_id=args.experiment_id, environment=environment)

    print("🔍 Filtering MLflow runs...")
    print()

    # Build filter description
    filters_applied = []
    if args.min_calmar:
        filters_applied.append(f"Calmar > {args.min_calmar}")
    if args.max_drawdown:
        filters_applied.append(f"Max DD < {args.max_drawdown}")
    if args.min_sharpe:
        filters_applied.append(f"Sharpe > {args.min_sharpe}")
    if args.pred_interval:
        filters_applied.append(f"Interval = {args.pred_interval}")

    if filters_applied:
        print(f"Filters: {', '.join(filters_applied)}")
    else:
        print("No filters applied - showing all runs")
    print()

    # Apply filters
    filtered_runs = filter_obj.filter_runs_by_metrics(
        min_calmar=args.min_calmar,
        max_drawdown=args.max_drawdown,
        min_sharpe=args.min_sharpe,
        pred_interval=args.pred_interval,
        max_runs=args.max_runs
    )

    if not filtered_runs:
        print("❌ No runs matched your criteria!")
        return

    # Sort by Calmar ratio
    filtered_runs.sort(key=lambda x: x['data']['metrics'].get('calmar_test', 0), reverse=True)

    # Per-symbol analysis
    print_per_symbol_analysis(filtered_runs, top_n=args.top_n)

    # Best symbol per run
    if len(filtered_runs) > 1:
        print_best_symbol_per_run(filtered_runs[:args.top_n])


if __name__ == "__main__":
    main()
