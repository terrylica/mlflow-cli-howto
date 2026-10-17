#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "mlflow-cli-agent",
# ]
# ///
"""
Find recent training runs with ATR models.

Intent: Search MLflow experiments for runs containing ATR keyword in model names.
Abstraction: Uses mlflow-cli-agent library for credential management.

SLOs:
- Availability: Fail fast on connection errors
- Correctness: Accurate keyword matching in model names
- Observability: Progress indicators and match reporting
- Maintainability: Zero hardcoded credentials or experiment IDs
"""

import json
import sys
from datetime import datetime
from typing import List, Dict, Any

from mlflow_cli_agent import MLflowCLI


def search_runs_for_keyword(
    client: MLflowCLI,
    experiment_ids: List[str],
    keyword: str,
    max_runs_per_experiment: int = 50
) -> List[Dict[str, Any]]:
    """
    Search runs across multiple experiments for keyword in model names.

    Returns list of matching runs with details sorted by recency.
    """
    matches = []

    for exp_id in experiment_ids:
        print(f"Searching experiment {exp_id}...", file=sys.stderr)

        # List runs from experiment
        result = client.run_command(["runs", "list", "--experiment-id", exp_id])
        output = result.stdout

        # Parse table output to extract run IDs
        lines = output.strip().split('\n')
        run_ids = []

        for line in lines[2:]:  # Skip header and separator
            parts = line.split()
            if len(parts) >= 3:
                run_id = parts[-1]  # Last column is ID
                if run_id and not run_id.replace('-', '').replace(' ', ''):
                    continue
                run_ids.append(run_id)

        # Check each run for keyword (limit for performance)
        for run_id in run_ids[:max_runs_per_experiment]:
            try:
                # Get run details
                result = client.run_command(["runs", "describe", "--run-id", run_id])
                run_data = json.loads(result.stdout)

                # Extract model names from parameters
                params = run_data.get('data', {}).get('params', {})
                long_model_name = params.get('long_model_name', '')
                short_model_name = params.get('short_model_name', '')

                # Check both model names for keyword (case-insensitive)
                model_name = long_model_name or short_model_name or params.get('model_name', '')

                if keyword.lower() in long_model_name.lower() or keyword.lower() in short_model_name.lower():
                    # Extract useful information
                    info = run_data.get('info', {})
                    metrics = run_data.get('data', {}).get('metrics', {})
                    params = run_data.get('data', {}).get('params', {})

                    match = {
                        'run_id': run_id,
                        'experiment_id': exp_id,
                        'long_model_name': long_model_name,
                        'short_model_name': short_model_name,
                        'status': info.get('status', 'UNKNOWN'),
                        'start_time': info.get('start_time', 0),
                        'end_time': info.get('end_time', 0),
                        'calmar_test': metrics.get('calmar_test'),
                        'calmar_train': metrics.get('calmar_train'),
                        'sharpe_test': metrics.get('sharpe_test'),
                        'max_dd_test': metrics.get('max_dd_test'),
                        'target_symbols': params.get('target_symbols', ''),
                        'pred_interval': params.get('pred_interval', ''),
                    }
                    matches.append(match)
                    print(f"  Found: {model_name}", file=sys.stderr)

            except Exception as e:
                print(f"  Error processing run {run_id}: {e}", file=sys.stderr)
                continue

    # Sort by start_time (most recent first)
    matches.sort(key=lambda x: x['start_time'], reverse=True)

    return matches


def format_timestamp(ts_ms: int) -> str:
    """Convert MLflow timestamp (milliseconds) to readable format."""
    if ts_ms:
        dt = datetime.fromtimestamp(ts_ms / 1000)
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    return 'N/A'


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description='Find recent training runs with specific keyword in model names'
    )
    parser.add_argument(
        '--keyword',
        default='ATR',
        help='Keyword to search in model names (default: ATR)'
    )
    parser.add_argument(
        '--experiments',
        default='1,11,29,30',
        help='Comma-separated experiment IDs to search (default: 1,11,29,30)'
    )
    parser.add_argument(
        '--max-runs',
        type=int,
        default=50,
        help='Max runs to check per experiment (default: 50)'
    )

    args = parser.parse_args()

    # Initialize MLflow client with Doppler credentials
    client = MLflowCLI(environment='dev')

    # Parse experiment IDs
    experiment_ids = [eid.strip() for eid in args.experiments.split(',')]

    print(f"\nSearching for '{args.keyword}' models in experiments: {', '.join(experiment_ids)}", file=sys.stderr)
    print(f"Max runs per experiment: {args.max_runs}\n", file=sys.stderr)

    # Search for keyword
    matches = search_runs_for_keyword(
        client,
        experiment_ids,
        args.keyword,
        args.max_runs
    )

    if not matches:
        print(f"\nNo models found containing '{args.keyword}'", file=sys.stderr)
        sys.exit(1)

    # Display results
    print(f"\n{'='*100}")
    print(f"Found {len(matches)} {args.keyword} model(s)")
    print(f"{'='*100}\n")

    for i, match in enumerate(matches, 1):
        print(f"Rank {i}:")
        print(f"  Run ID: {match['run_id']}")
        print(f"  Experiment: {match['experiment_id']}")
        if match['long_model_name']:
            print(f"  Long Model: {match['long_model_name']}")
        if match['short_model_name']:
            print(f"  Short Model: {match['short_model_name']}")
        print(f"  Status: {match['status']}")
        print(f"  Start Time: {format_timestamp(match['start_time'])}")
        print(f"  Symbol: {match['target_symbols']}")
        print(f"  Interval: {match['pred_interval']}")

        if match['calmar_test'] is not None:
            print(f"  Calmar Test: {match['calmar_test']:.4f}")
        if match['calmar_train'] is not None:
            print(f"  Calmar Train: {match['calmar_train']:.4f}")
            if match['calmar_test'] is not None:
                gap = abs(match['calmar_train'] - match['calmar_test'])
                print(f"  Train/Test Gap: {gap:.4f} {'⚠️ Overfitting!' if gap > 0.05 else '✓'}")
        if match['sharpe_test'] is not None:
            print(f"  Sharpe Ratio: {match['sharpe_test']:.4f}")
        if match['max_dd_test'] is not None:
            print(f"  Max Drawdown: {match['max_dd_test']:.4f} ({match['max_dd_test']*100:.1f}%)")

        print()

    # Summary
    recent_count = sum(1 for m in matches[:10])
    print(f"Most recent 10 models: {recent_count} found")
    print(f"Use 'uv run mlflow-agent describe <run_id>' for full details\n")


if __name__ == "__main__":
    main()
