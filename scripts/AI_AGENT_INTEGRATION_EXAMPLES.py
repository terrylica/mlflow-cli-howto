"""
MLflow CLI Integration Examples for AI Agents
==============================================

Practical Python examples for integrating MLflow CLI into AI agent workflows.
All examples use subprocess for CLI execution and JSON parsing.

Requirements:
- mlflow>=3.5.1
- Python 3.8+
"""

import json
import subprocess
import os
from typing import Dict, List, Optional, Any
from pathlib import Path
import pandas as pd


class MLflowCLI:
    """Abstraction layer for MLflow CLI operations."""

    def __init__(self, tracking_uri: str):
        """
        Initialize MLflow CLI wrapper.

        Args:
            tracking_uri: MLflow tracking URI (file://, http://, databricks)
        """
        self.tracking_uri = tracking_uri
        self.env = os.environ.copy()
        self.env["MLFLOW_TRACKING_URI"] = tracking_uri

    def _run_command(
        self,
        args: List[str],
        parse_json: bool = False
    ) -> Dict[str, Any] | str:
        """
        Execute MLflow CLI command.

        Args:
            args: Command arguments (e.g., ["runs", "describe", "--run-id", "123"])
            parse_json: Whether to parse output as JSON

        Returns:
            Parsed JSON dict or raw string output
        """
        cmd = ["mlflow"] + args
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            env=self.env
        )

        if result.returncode != 0:
            raise RuntimeError(f"MLflow command failed: {result.stderr}")

        if parse_json:
            return json.loads(result.stdout)
        return result.stdout


# ==============================================================================
# Example 1: Get Run Details
# ==============================================================================

def get_run_details(cli: MLflowCLI, run_id: str) -> Dict[str, Any]:
    """
    Get complete run metadata including metrics, params, and tags.

    Example output:
    {
        "info": {
            "run_id": "abc123",
            "experiment_id": "1",
            "status": "FINISHED",
            "start_time": 1761429090240,
            "end_time": 1761429090249
        },
        "data": {
            "metrics": {"accuracy": 0.95, "loss": 0.05},
            "params": {"learning_rate": "0.01", "epochs": "10"},
            "tags": {"mlflow.user": "terryli"}
        }
    }
    """
    return cli._run_command(
        ["runs", "describe", "--run-id", run_id],
        parse_json=True
    )


def extract_best_run_metrics(cli: MLflowCLI, run_id: str) -> Dict[str, float]:
    """Extract only metrics from a run."""
    run = get_run_details(cli, run_id)
    return run["data"]["metrics"]


def get_run_hyperparameters(cli: MLflowCLI, run_id: str) -> Dict[str, str]:
    """Extract only hyperparameters from a run."""
    run = get_run_details(cli, run_id)
    return run["data"]["params"]


# ==============================================================================
# Example 2: Search and Analyze Traces
# ==============================================================================

def search_traces(
    cli: MLflowCLI,
    experiment_id: str,
    filter_string: Optional[str] = None,
    max_results: int = 100,
    include_spans: bool = True,
    extract_fields: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Search for traces with optional filtering.

    Args:
        experiment_id: Experiment ID to search
        filter_string: Filter expression (e.g., "status = 'ERROR'")
        max_results: Maximum traces to return
        include_spans: Whether to include span data
        extract_fields: Fields to extract (e.g., "info.trace_id,info.state")

    Example:
        # Find all error traces
        errors = search_traces(
            cli, "123",
            filter_string="status = 'ERROR'"
        )

        # Find slow traces with only essential fields
        slow = search_traces(
            cli, "123",
            filter_string="execution_time_ms > 1000",
            extract_fields="info.trace_id,info.execution_duration_ms"
        )
    """
    args = [
        "traces", "search",
        "--experiment-id", experiment_id,
        "--output", "json",
        "--max-results", str(max_results)
    ]

    if filter_string:
        args.extend(["--filter-string", filter_string])

    if not include_spans:
        args.append("--no-include-spans")

    if extract_fields:
        args.extend(["--extract-fields", extract_fields])

    result = cli._run_command(args, parse_json=True)
    return result.get("traces", [])


def find_error_traces(cli: MLflowCLI, experiment_id: str) -> List[Dict[str, Any]]:
    """Find all traces with ERROR status."""
    return search_traces(
        cli,
        experiment_id,
        filter_string="status = 'ERROR'"
    )


def find_slow_traces(
    cli: MLflowCLI,
    experiment_id: str,
    threshold_ms: int = 1000
) -> List[Dict[str, Any]]:
    """Find traces slower than threshold."""
    return search_traces(
        cli,
        experiment_id,
        filter_string=f"execution_time_ms > {threshold_ms}"
    )


def analyze_trace_performance(
    cli: MLflowCLI,
    experiment_id: str
) -> Dict[str, Any]:
    """
    Analyze trace performance metrics.

    Returns:
        {
            "total_traces": 100,
            "error_count": 5,
            "avg_duration_ms": 250,
            "max_duration_ms": 1500,
            "slow_traces": [...]
        }
    """
    # Get all traces with essential fields only
    traces = search_traces(
        cli,
        experiment_id,
        extract_fields="info.trace_id,info.state,info.execution_duration_ms"
    )

    durations = [
        t["info"]["execution_duration_ms"]
        for t in traces
        if "execution_duration_ms" in t["info"]
    ]

    error_count = sum(1 for t in traces if t["info"]["state"] == "ERROR")

    return {
        "total_traces": len(traces),
        "error_count": error_count,
        "avg_duration_ms": sum(durations) / len(durations) if durations else 0,
        "max_duration_ms": max(durations) if durations else 0,
        "slow_traces": [
            t["info"]["trace_id"]
            for t in traces
            if t["info"].get("execution_duration_ms", 0) > 1000
        ]
    }


# ==============================================================================
# Example 3: Get Trace Details with Span Analysis
# ==============================================================================

def get_trace_details(
    cli: MLflowCLI,
    trace_id: str,
    extract_fields: Optional[str] = None
) -> Dict[str, Any]:
    """
    Get detailed trace information with optional field extraction.

    Example:
        # Get full trace
        trace = get_trace_details(cli, "tr-abc123")

        # Get only span names and types
        trace = get_trace_details(
            cli, "tr-abc123",
            extract_fields="data.spans.*.name,data.spans.*.attributes.mlflow.spanType"
        )
    """
    args = ["traces", "get", "--trace-id", trace_id]

    if extract_fields:
        args.extend(["--extract-fields", extract_fields])

    return cli._run_command(args, parse_json=True)


def analyze_trace_spans(cli: MLflowCLI, trace_id: str) -> List[Dict[str, Any]]:
    """
    Analyze span hierarchy and timing.

    Returns:
        [
            {
                "span_name": "my_function",
                "span_type": "AGENT",
                "duration_ms": 20,
                "parent_id": null
            },
            ...
        ]
    """
    trace = get_trace_details(cli, trace_id)
    spans = trace.get("data", {}).get("spans", [])

    analyzed_spans = []
    for span in spans:
        start = span.get("start_time_unix_nano", 0)
        end = span.get("end_time_unix_nano", 0)
        duration_ms = (end - start) / 1_000_000  # nanoseconds to milliseconds

        analyzed_spans.append({
            "span_name": span.get("name"),
            "span_type": span.get("attributes", {}).get("mlflow.spanType"),
            "duration_ms": duration_ms,
            "parent_id": span.get("parent_span_id")
        })

    return analyzed_spans


# ==============================================================================
# Example 4: Bulk Data Export and Analysis
# ==============================================================================

def export_experiment_csv(
    cli: MLflowCLI,
    experiment_id: str,
    output_path: Path
) -> Path:
    """
    Export experiment data to CSV.

    Returns:
        Path to CSV file
    """
    args = [
        "experiments", "csv",
        "--experiment-id", experiment_id,
        "--filename", str(output_path)
    ]

    cli._run_command(args, parse_json=False)
    return output_path


def find_best_run_from_csv(csv_path: Path, metric_name: str) -> Dict[str, Any]:
    """
    Find best run from exported CSV.

    Args:
        csv_path: Path to CSV file
        metric_name: Metric to optimize (e.g., "metrics.accuracy")

    Returns:
        {
            "run_id": "abc123",
            "metric_value": 0.95,
            "params": {...}
        }
    """
    df = pd.read_csv(csv_path)

    # Find row with best metric
    best_idx = df[metric_name].idxmax()
    best_row = df.iloc[best_idx]

    # Extract params
    params = {
        col.replace("params.", ""): best_row[col]
        for col in df.columns
        if col.startswith("params.")
    }

    return {
        "run_id": best_row["run_id"],
        "metric_value": best_row[metric_name],
        "params": params
    }


# ==============================================================================
# Example 5: Artifact Management
# ==============================================================================

def list_artifacts(
    cli: MLflowCLI,
    run_id: str,
    artifact_path: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    List artifacts for a run.

    Returns:
        [
            {
                "path": "model/model.pkl",
                "is_dir": false,
                "file_size": 1024
            },
            ...
        ]
    """
    args = ["artifacts", "list", "--run-id", run_id]

    if artifact_path:
        args.extend(["--artifact-path", artifact_path])

    return cli._run_command(args, parse_json=True)


def download_artifact(
    cli: MLflowCLI,
    run_id: str,
    artifact_path: str,
    local_path: Path
) -> Path:
    """Download artifact to local path."""
    args = [
        "artifacts", "download",
        "--run-id", run_id,
        "--artifact-path", artifact_path,
        "--dst-path", str(local_path)
    ]

    cli._run_command(args, parse_json=False)
    return local_path


# ==============================================================================
# Example 6: AI Agent Workflows
# ==============================================================================

class MLflowAIAgentWorkflows:
    """High-level workflows for AI agents."""

    def __init__(self, cli: MLflowCLI):
        self.cli = cli

    def monitor_genai_errors(self, experiment_id: str) -> Dict[str, Any]:
        """
        Monitor GenAI traces for errors and provide summary.

        Returns:
            {
                "total_traces": 100,
                "error_count": 5,
                "error_traces": [
                    {
                        "trace_id": "tr-abc123",
                        "execution_duration_ms": 500,
                        "error_message": "..."
                    }
                ]
            }
        """
        # Get all traces
        all_traces = search_traces(
            self.cli,
            experiment_id,
            extract_fields="info.trace_id,info.state,info.execution_duration_ms"
        )

        # Get error traces with full details
        error_traces = find_error_traces(self.cli, experiment_id)

        return {
            "total_traces": len(all_traces),
            "error_count": len(error_traces),
            "error_traces": [
                {
                    "trace_id": t["info"]["trace_id"],
                    "execution_duration_ms": t["info"].get("execution_duration_ms"),
                    "error_message": t["info"].get("trace_metadata", {}).get("error")
                }
                for t in error_traces
            ]
        }

    def analyze_run_performance(
        self,
        experiment_id: str,
        metric_name: str = "accuracy"
    ) -> Dict[str, Any]:
        """
        Analyze experiment performance and find best run.

        Returns:
            {
                "best_run_id": "abc123",
                "best_metric_value": 0.95,
                "best_params": {...},
                "total_runs": 50,
                "avg_metric_value": 0.85
            }
        """
        # Export to CSV
        csv_path = Path("/tmp/experiment_export.csv")
        export_experiment_csv(self.cli, experiment_id, csv_path)

        # Analyze CSV
        df = pd.read_csv(csv_path)
        metric_col = f"metrics.{metric_name}"

        if metric_col not in df.columns:
            raise ValueError(f"Metric {metric_name} not found in experiment")

        # Find best run
        best_idx = df[metric_col].idxmax()
        best_row = df.iloc[best_idx]

        # Extract params
        params = {
            col.replace("params.", ""): best_row[col]
            for col in df.columns
            if col.startswith("params.")
        }

        return {
            "best_run_id": best_row["run_id"],
            "best_metric_value": best_row[metric_col],
            "best_params": params,
            "total_runs": len(df),
            "avg_metric_value": df[metric_col].mean()
        }

    def trace_llm_call_chain(self, trace_id: str) -> List[Dict[str, Any]]:
        """
        Extract LLM call chain from trace.

        Returns:
            [
                {
                    "span_name": "openai_completion",
                    "span_type": "LLM",
                    "input": "What is MLflow?",
                    "output": "MLflow is...",
                    "duration_ms": 500
                }
            ]
        """
        trace = get_trace_details(
            self.cli,
            trace_id,
            extract_fields="data.spans.*"
        )

        spans = trace.get("data", {}).get("spans", [])
        llm_calls = []

        for span in spans:
            span_type = span.get("attributes", {}).get("mlflow.spanType")

            # Filter for LLM spans
            if span_type and "LLM" in span_type:
                start = span.get("start_time_unix_nano", 0)
                end = span.get("end_time_unix_nano", 0)
                duration_ms = (end - start) / 1_000_000

                llm_calls.append({
                    "span_name": span.get("name"),
                    "span_type": span_type,
                    "input": span.get("attributes", {}).get("mlflow.spanInputs"),
                    "output": span.get("attributes", {}).get("mlflow.spanOutputs"),
                    "duration_ms": duration_ms
                })

        return llm_calls


# ==============================================================================
# Example 7: Claude Code Integration
# ==============================================================================

def setup_claude_tracing(
    tracking_uri: str,
    experiment_id: str,
    directory: Optional[Path] = None
) -> None:
    """
    Setup automatic Claude Code tracing.

    Args:
        tracking_uri: MLflow tracking URI
        experiment_id: Experiment ID for traces
        directory: Directory to setup (default: current)
    """
    args = [
        "autolog", "claude",
        "-u", tracking_uri,
        "-e", experiment_id
    ]

    if directory:
        args.append(str(directory))

    subprocess.run(args, check=True)


def check_claude_tracing_status(directory: Optional[Path] = None) -> str:
    """Check Claude Code tracing status."""
    args = ["autolog", "claude", "--status"]

    if directory:
        args.append(str(directory))

    result = subprocess.run(args, capture_output=True, text=True)
    return result.stdout


def disable_claude_tracing(directory: Optional[Path] = None) -> None:
    """Disable Claude Code tracing."""
    args = ["autolog", "claude", "--disable"]

    if directory:
        args.append(str(directory))

    subprocess.run(args, check=True)


# ==============================================================================
# Example Usage
# ==============================================================================

if __name__ == "__main__":
    # Initialize CLI
    cli = MLflowCLI(tracking_uri="file:///tmp/mlruns")

    # Example 1: Get run details
    run = get_run_details(cli, "6e7a611d1e4c498f8e862529f9af9d98")
    print(f"Run status: {run['info']['status']}")
    print(f"Metrics: {run['data']['metrics']}")

    # Example 2: Search for error traces
    errors = find_error_traces(cli, "200087079280821310")
    print(f"Found {len(errors)} error traces")

    # Example 3: Analyze trace performance
    perf = analyze_trace_performance(cli, "200087079280821310")
    print(f"Average duration: {perf['avg_duration_ms']}ms")
    print(f"Error rate: {perf['error_count']}/{perf['total_traces']}")

    # Example 4: Export and analyze experiment
    csv_path = export_experiment_csv(
        cli,
        "200087079280821310",
        Path("/tmp/experiment.csv")
    )
    best_run = find_best_run_from_csv(csv_path, "metrics.accuracy")
    print(f"Best run: {best_run['run_id']} with accuracy {best_run['metric_value']}")

    # Example 5: High-level workflows
    workflows = MLflowAIAgentWorkflows(cli)

    # Monitor GenAI errors
    error_summary = workflows.monitor_genai_errors("200087079280821310")
    print(f"Error summary: {error_summary}")

    # Analyze run performance
    perf_summary = workflows.analyze_run_performance("200087079280821310", "accuracy")
    print(f"Best run: {perf_summary['best_run_id']} with params {perf_summary['best_params']}")

    # Example 6: Setup Claude tracing
    setup_claude_tracing(
        tracking_uri="databricks",
        experiment_id="123456789",
        directory=Path("/path/to/project")
    )

    # Check status
    status = check_claude_tracing_status(Path("/path/to/project"))
    print(f"Claude tracing status: {status}")
