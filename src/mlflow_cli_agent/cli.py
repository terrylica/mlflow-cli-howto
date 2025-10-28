"""
MLflow CLI Agent - Simplified command-line interface.

Intent: Reduce MLflow command complexity from 219 chars to ~25 chars.
Abstraction: Hide Doppler integration, expose high-level operations.
"""

import json
import sys

import click
from rich.console import Console
from rich.table import Table

from mlflow_cli_agent import MLflowCLI, __version__

console = Console()
console_err = Console(stderr=True)


@click.group()
@click.version_option(version=__version__, prog_name="mlflow-agent")
@click.option(
    "--environment",
    "-e",
    envvar="MLFLOW_ENV",
    help="Environment name (dev/staging/prod) - loads from config/mlflow_config.yaml",
    show_default="Uses default_environment from config",
)
@click.pass_context
def cli(ctx, environment: str):
    """
    MLflow CLI Agent - Simplified MLflow operations with multi-environment support.

    Reduces command complexity from 219 characters to ~25 characters.
    Supports environment switching via MLFLOW_ENV variable or --environment flag.

    Examples:
        mlflow-agent experiments
        MLFLOW_ENV=staging mlflow-agent experiments
        mlflow-agent --environment=prod experiments
    """
    ctx.ensure_object(dict)
    try:
        ctx.obj["client"] = MLflowCLI(environment=environment)

        # Log environment being used (observability SLO)
        env_name = ctx.obj["client"].environment or "default"
        console_err.print(f"[dim]Using environment: {env_name}[/dim]")
    except RuntimeError as e:
        console_err.print(f"[red]Error:[/red] {e}")
        sys.exit(1)


@cli.command()
@click.pass_context
def experiments(ctx):
    """List all MLflow experiments."""
    client: MLflowCLI = ctx.obj["client"]

    try:
        result = client.run_command(["experiments", "search"])
        console.print(result.stdout)
    except Exception as e:
        console_err.print(f"[red]Error:[/red] {e}")
        sys.exit(1)


@cli.command()
@click.argument("experiment_id")
@click.pass_context
def runs(ctx, experiment_id: str):
    """List runs in an experiment."""
    client: MLflowCLI = ctx.obj["client"]

    try:
        result = client.run_command(["runs", "list", "--experiment-id", experiment_id])
        console.print(result.stdout)
    except Exception as e:
        console_err.print(f"[red]Error:[/red] {e}")
        sys.exit(1)


@cli.command()
@click.argument("run_id")
@click.pass_context
def describe(ctx, run_id: str):
    """Get detailed information about a run."""
    client: MLflowCLI = ctx.obj["client"]

    try:
        result = client.run_command(["runs", "describe", "--run-id", run_id])

        # Parse JSON and display formatted output
        run_data = json.loads(result.stdout)

        table = Table(title=f"Run: {run_id[:8]}...")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")

        # Add basic info
        info = run_data.get("info", {})
        table.add_row("Status", info.get("status", "N/A"))
        table.add_row("Run Name", info.get("run_name", "N/A"))
        table.add_row("Experiment ID", info.get("experiment_id", "N/A"))

        # Add metrics count
        metrics = run_data.get("data", {}).get("metrics", {})
        table.add_row("Metrics Count", str(len(metrics)))

        # Add params count
        params = run_data.get("data", {}).get("params", {})
        table.add_row("Params Count", str(len(params)))

        console.print(table)

        # Show top metrics
        if metrics:
            console.print("\n[bold]Top Metrics:[/bold]")
            for key, value in list(metrics.items())[:10]:
                console.print(f"  {key}: {value}")

    except Exception as e:
        console_err.print(f"[red]Error:[/red] {e}")
        sys.exit(1)


@cli.command()
@click.option(
    "--pattern",
    "-p",
    help="Name pattern for experiment discovery (regex)",
    required=False,
)
@click.option(
    "--latest",
    "-l",
    is_flag=True,
    help="Show only latest experiments",
    default=False,
)
@click.pass_context
def discover(ctx, pattern: str, latest: bool):
    """
    Discover experiments without hardcoded IDs.

    Intent: Enable dynamic experiment discovery via name patterns.
    Abstraction: Hide experiment ID lookups, expose pattern-based discovery.

    SLOs:
    - Availability: Fails fast if no experiments match pattern
    - Correctness: Matches experiments accurately via regex
    - Observability: Shows match count and experiment details
    - Maintainability: Zero hardcoded experiment IDs in user code

    Examples:
        mlflow-agent discover --pattern "crypto_.*"
        mlflow-agent discover --pattern "backtest" --latest
    """
    import re

    client: MLflowCLI = ctx.obj["client"]

    try:
        # Fetch all experiments
        result = client.run_command(["experiments", "search"])
        output = result.stdout

        # Parse table output
        lines = output.strip().split('\n')
        if len(lines) < 2:
            console.print("[yellow]No experiments found[/yellow]")
            return

        experiments = []
        for line in lines[2:]:  # Skip header and separator
            parts = line.split()
            if len(parts) >= 2:
                exp_id = parts[0]
                exp_name = parts[1]
                # Skip separator lines
                if not exp_id.replace('-', '').replace(' ', ''):
                    continue
                experiments.append({"id": exp_id, "name": exp_name})

        # Filter by pattern if provided
        if pattern:
            regex = re.compile(pattern)
            experiments = [e for e in experiments if regex.search(e["name"])]

        # Filter for latest if requested
        if latest:
            experiments = experiments[:5]

        if not experiments:
            if pattern:
                console.print(f"[yellow]No experiments matching pattern '{pattern}'[/yellow]")
            else:
                console.print("[yellow]No experiments found[/yellow]")
            sys.exit(1)

        # Display results
        table = Table(title=f"Discovered Experiments ({len(experiments)} found)")
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="green")

        for exp in experiments:
            table.add_row(exp["id"], exp["name"])

        console.print(table)

        # Observability: Log discovery stats to stderr
        console_err.print(f"\n[dim]Discovered {len(experiments)} experiment(s)[/dim]")

    except Exception as e:
        console_err.print(f"[red]Error:[/red] {e}")
        sys.exit(1)


def main():
    """Entry point for mlflow-agent CLI."""
    cli(obj={})


if __name__ == "__main__":
    main()
