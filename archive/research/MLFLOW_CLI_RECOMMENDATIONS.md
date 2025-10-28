# MLflow CLI Recommendations for AI Agent Compatibility

**Version:** 1.0
**Date:** 2025-10-25
**Context:** Recommendations based on empirical research of modern CLI tools and AI agent interaction patterns

---

## Executive Summary

Based on comprehensive research of modern CLI tools (cargo, gh, kubectl, wandb) and industry best practices for AI agent-friendly CLIs, this document provides specific, actionable recommendations for MLflow CLI design.

**Core Principle:** Treat CLI output as a versioned API contract. AI agents rely on stable, machine-parseable output formats as much as developers rely on stable Python APIs.

---

## Priority 1: Essential for AI Agents

### 1.1 Add `--format json` to All Read Operations

**Current State:** MLflow CLI likely uses text tables or custom formatting.

**Recommended Change:**

```bash
# Query operations should support JSON output
mlflow experiments list --format json
mlflow runs list --experiment-id 1 --format json
mlflow models list --format json
mlflow artifacts list --run-id abc123 --format json
```

**Implementation:**

```python
import click
import json

@click.command()
@click.option('--format', type=click.Choice(['table', 'json', 'csv']), default='table')
def list_experiments(format):
    experiments = get_experiments()

    if format == 'json':
        print(json.dumps([exp.to_dict() for exp in experiments], indent=2))
    elif format == 'csv':
        # CSV output
        pass
    else:
        # Pretty table for humans
        print_table(experiments)
```

**Testing:**

- Validate JSON output against JSON Schema
- Ensure all fields are included (no truncation)
- Test piping: `mlflow experiments list --format json | jq '.[] | .name'`

---

### 1.2 Stream Training Progress as NDJSON

**Current State:** `mlflow run` likely blocks until completion or shows basic logs.

**Recommended Change:**

```bash
# Stream metrics in real-time as NDJSON
mlflow run --format json my-project/

# Output (one JSON object per line):
{"type": "start", "run_id": "abc123", "experiment_id": "1", "timestamp": 1635789000}
{"type": "metric", "run_id": "abc123", "key": "train_loss", "value": 0.52, "step": 1, "timestamp": 1635789001}
{"type": "metric", "run_id": "abc123", "key": "train_accuracy", "value": 0.73, "step": 1, "timestamp": 1635789001}
{"type": "metric", "run_id": "abc123", "key": "train_loss", "value": 0.41, "step": 2, "timestamp": 1635789002}
{"type": "complete", "run_id": "abc123", "status": "FINISHED", "duration_seconds": 42.3, "timestamp": 1635789042}
```

**Benefits:**

- AI agents can monitor progress in real-time
- Can detect training issues early (loss diverging, NaN values)
- Can build live dashboards or alerts
- No need to poll MLflow tracking server

**Implementation:**

```python
def stream_run_progress(run_id):
    """Stream run progress as NDJSON events"""
    import json
    import sys

    # Start event
    print(json.dumps({
        "type": "start",
        "run_id": run_id,
        "timestamp": time.time()
    }), flush=True)

    # Subscribe to metric updates
    while run_status != "FINISHED":
        metrics = get_latest_metrics(run_id)
        for metric in metrics:
            print(json.dumps({
                "type": "metric",
                "run_id": run_id,
                "key": metric.key,
                "value": metric.value,
                "step": metric.step,
                "timestamp": metric.timestamp
            }), flush=True)

        time.sleep(1)  # Poll interval

    # Complete event
    print(json.dumps({
        "type": "complete",
        "run_id": run_id,
        "status": run_status,
        "timestamp": time.time()
    }), flush=True)
```

**Testing:**

- Verify each line is valid JSON
- Ensure immediate flush (no buffering)
- Test graceful shutdown (SIGTERM)
- Test error cases (run fails, network issues)

---

### 1.3 Implement Semantic Exit Codes

**Current State:** Probably uses 0/1 for success/failure.

**Recommended Change:**

```python
# Define exit codes in mlflow/cli/constants.py
EXIT_SUCCESS = 0
EXIT_VALIDATION_ERROR = 1      # Bad arguments, retry possible
EXIT_NETWORK_ERROR = 2         # Network issue, retry with backoff
EXIT_AUTH_ERROR = 3            # Authentication failed
EXIT_NOT_FOUND = 4             # Run/experiment not found
EXIT_PERMISSION_ERROR = 5      # Permission denied
EXIT_CONFIG_ERROR = 6          # Invalid MLflow config
EXIT_INTERNAL_ERROR = 10       # MLflow internal error
```

**Usage:**

```python
def delete_experiment(experiment_id):
    try:
        client.delete_experiment(experiment_id)
        return EXIT_SUCCESS
    except AuthenticationException:
        print_error("AuthenticationError", "Please run 'mlflow auth login'")
        return EXIT_AUTH_ERROR
    except NotFoundException:
        print_error("NotFoundError", f"Experiment {experiment_id} not found")
        return EXIT_NOT_FOUND
```

**Document in Help:**

```bash
$ mlflow run --help

Exit Codes:
  0  - Success
  1  - Validation error (bad arguments)
  2  - Network error (transient, retryable)
  3  - Authentication error (need credentials)
  4  - Resource not found
  5  - Permission denied
  6  - Configuration error
  10 - Internal MLflow error
```

**Testing:**

- Verify correct exit code for each error type
- Test in shell: `mlflow run bad-project; echo $?`
- Document all exit codes in CLI reference

---

### 1.4 Disable Interactive Prompts in Non-TTY

**Current State:** Unknown if MLflow CLI has interactive prompts.

**Recommended Pattern:**

```python
import sys
import os

def should_prompt():
    """Determine if interactive prompts should be shown"""
    # Explicit flag
    if '--yes' in sys.argv or '--no-prompt' in sys.argv:
        return False

    # CI environment
    if os.getenv('CI') or os.getenv('MLFLOW_ASSUME_YES'):
        return False

    # Not a terminal
    if not sys.stdin.isatty():
        return False

    return True

def confirm_delete(experiment_name):
    """Confirm destructive action"""
    if not should_prompt():
        return True  # Auto-confirm in non-interactive mode

    response = input(f"Delete experiment '{experiment_name}'? (y/N): ")
    return response.lower() == 'y'
```

**Add Flags:**

```bash
# Provide explicit override
mlflow experiments delete --experiment-id 1 --yes

# Or environment variable
export MLFLOW_ASSUME_YES=1
mlflow experiments delete --experiment-id 1
```

**Testing:**

- Test in CI environment (auto-confirms)
- Test with piped input (auto-confirms)
- Test with `--yes` flag
- Test in normal TTY (prompts)

---

### 1.5 Respect `NO_COLOR` Environment Variable

**Current State:** Unknown.

**Recommended Implementation:**

```python
import os

def should_use_color():
    """Determine if colored output should be used"""
    # Explicit flag
    if '--no-color' in sys.argv:
        return False

    # NO_COLOR environment variable (standard)
    if os.getenv('NO_COLOR'):
        return False

    # Not a terminal
    if not sys.stdout.isatty():
        return False

    return True

# Apply to all output
if should_use_color():
    import click
    click.style('Success', fg='green')
else:
    print('Success')
```

**Standards:**

- Follow https://no-color.org/
- Auto-disable color when output is piped
- Provide `--no-color` flag for explicit control

---

### 1.6 Structured Error Messages

**Current State:** Errors likely go to stderr as plain text.

**Recommended Change:**

```python
def print_error(error_type, message, retryable=False, details=None):
    """Print structured error to stderr"""
    error_obj = {
        "error": message,
        "error_type": error_type,
        "retryable": retryable,
        "timestamp": int(time.time())
    }

    if details:
        error_obj["details"] = details

    # Always JSON to stderr
    print(json.dumps(error_obj), file=sys.stderr, flush=True)

# Usage
try:
    run_training()
except NetworkException as e:
    print_error(
        "NetworkError",
        "Failed to connect to MLflow tracking server",
        retryable=True,
        details={"endpoint": tracking_uri, "timeout": 30}
    )
    sys.exit(EXIT_NETWORK_ERROR)
```

**Output to stderr:**

```json
{
  "error": "Failed to connect to MLflow tracking server",
  "error_type": "NetworkError",
  "retryable": true,
  "timestamp": 1635789042,
  "details": {
    "endpoint": "http://localhost:5000",
    "timeout": 30
  }
}
```

**Benefits:**

- AI agents can parse errors programmatically
- Determine retry strategy based on `retryable` flag
- Extract details for debugging

---

## Priority 2: Highly Recommended

### 2.1 Add `--no-progress` Flag

**Applies to:** Any long-running operations that show progress bars.

**Current State:** Unknown if MLflow has progress bars.

**Recommendation:**

```python
@click.command()
@click.option('--no-progress', is_flag=True, help='Disable progress bar')
def download_artifacts(run_id, no_progress):
    if no_progress or not sys.stdout.isatty():
        # No progress bar, just log milestones
        print(f"Downloading artifacts from run {run_id}...")
        download_files()
        print(f"Downloaded {num_files} files")
    else:
        # Show progress bar for humans
        with tqdm(total=total_size) as pbar:
            download_files(callback=pbar.update)
```

**Auto-Detection:**

```python
def should_show_progress():
    """Auto-disable progress bars for non-TTY"""
    if '--no-progress' in sys.argv:
        return False
    if not sys.stdout.isatty():
        return False
    return True
```

---

### 2.2 Version JSON Output Schema

**Recommendation:** Include schema version in all JSON output.

```json
{
  "schema_version": "1.0",
  "type": "experiment_list",
  "experiments": [
    {
      "experiment_id": "1",
      "name": "my-experiment",
      "lifecycle_stage": "active"
    }
  ]
}
```

**Benefits:**

- Breaking changes can be detected by clients
- Allows gradual migration (support v1.0 and v2.0 simultaneously)
- Clear contract versioning

**Implementation:**

```python
SCHEMA_VERSION = "1.0"

def serialize_experiments(experiments):
    return {
        "schema_version": SCHEMA_VERSION,
        "type": "experiment_list",
        "experiments": [exp.to_dict() for exp in experiments]
    }
```

**Versioning Rules:**

- Increment minor version for new fields (backward compatible)
- Increment major version for removed/renamed fields (breaking)
- Document schema in JSON Schema format

---

### 2.3 Add `--dry-run` Mode

**Applies to:** Destructive operations.

**Example:**

```bash
# Preview what would be deleted
mlflow experiments delete --experiment-id 1 --dry-run

# Output:
{
  "dry_run": true,
  "action": "delete_experiment",
  "experiment_id": "1",
  "experiment_name": "my-experiment",
  "runs_count": 42,
  "artifacts_size_mb": 1024,
  "confirmation_required": true
}
```

**Benefits:**

- AI agents can preview destructive actions
- Validate permissions before actual deletion
- Provide cost estimates (time, storage)

---

### 2.4 Support `--timeout` for Long Operations

**Example:**

```bash
# Fail if run doesn't complete in 5 minutes
mlflow run --timeout 300 my-project/

# Output on timeout:
{
  "error": "Operation timed out after 300 seconds",
  "error_type": "TimeoutError",
  "retryable": false,
  "run_id": "abc123",
  "run_status": "RUNNING"
}
```

**Exit Code:** Use dedicated timeout exit code (e.g., 124, like GNU timeout).

---

### 2.5 Provide Field Selection for JSON Output

**Example:**

```bash
# Select only specific fields (like gh CLI)
mlflow runs list --format json --fields run_id,status,start_time,metrics.loss

# Output:
[
  {
    "run_id": "abc123",
    "status": "FINISHED",
    "start_time": 1635789000,
    "metrics": {"loss": 0.42}
  }
]
```

**Benefits:**

- Reduce token usage for AI agents
- Faster parsing
- Clear intent (only need specific fields)

---

## Priority 3: Nice-to-Have

### 3.1 Machine-Readable Documentation

**Recommendation:** Provide JSON schema for all CLI output.

**Structure:**

```
mlflow-cli-schemas/
  v1.0/
    experiments-list.schema.json
    runs-list.schema.json
    metrics-stream.schema.json
```

**Example Schema (experiments-list.schema.json):**

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "schema_version": { "type": "string", "const": "1.0" },
    "type": { "type": "string", "const": "experiment_list" },
    "experiments": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "experiment_id": { "type": "string" },
          "name": { "type": "string" },
          "lifecycle_stage": { "type": "string", "enum": ["active", "deleted"] }
        },
        "required": ["experiment_id", "name"]
      }
    }
  },
  "required": ["schema_version", "type", "experiments"]
}
```

**Testing:**

```python
import jsonschema

def test_experiments_list_output():
    output = subprocess.check_output(['mlflow', 'experiments', 'list', '--format', 'json'])
    data = json.loads(output)

    with open('schemas/v1.0/experiments-list.schema.json') as f:
        schema = json.load(f)

    jsonschema.validate(data, schema)  # Raises if invalid
```

---

### 3.2 Watch Mode for Run Monitoring

**Example:**

```bash
# Watch run progress (like kubectl get pods --watch)
mlflow runs watch --run-id abc123 --format json

# Output (streaming NDJSON):
{"type": "status", "run_id": "abc123", "status": "RUNNING", "timestamp": 1635789000}
{"type": "metric", "run_id": "abc123", "key": "loss", "value": 0.52, "step": 1, "timestamp": 1635789001}
{"type": "metric", "run_id": "abc123", "key": "loss", "value": 0.41, "step": 2, "timestamp": 1635789002}
{"type": "status", "run_id": "abc123", "status": "FINISHED", "timestamp": 1635789042}
```

**Implementation:**

```python
def watch_run(run_id, format='json'):
    """Stream run updates until completion"""
    last_step = -1

    while True:
        run = mlflow.get_run(run_id)

        # Stream new metrics
        metrics = get_metrics_since_step(run_id, last_step)
        for metric in metrics:
            if format == 'json':
                print(json.dumps({
                    "type": "metric",
                    "run_id": run_id,
                    "key": metric.key,
                    "value": metric.value,
                    "step": metric.step,
                    "timestamp": metric.timestamp
                }), flush=True)
            last_step = max(last_step, metric.step)

        # Check status
        if run.info.status in ["FINISHED", "FAILED", "KILLED"]:
            print(json.dumps({
                "type": "status",
                "run_id": run_id,
                "status": run.info.status,
                "timestamp": time.time()
            }), flush=True)
            break

        time.sleep(1)  # Poll interval
```

---

### 3.3 Model Context Protocol (MCP) Integration

**Future Direction:** Adopt MCP for capability discovery.

**What is MCP?**

- Model Context Protocol from Anthropic
- Allows AI agents to discover tool capabilities dynamically
- Tools describe themselves via JSON schemas

**Example MCP Descriptor:**

```json
{
  "name": "mlflow",
  "description": "ML experiment tracking and model registry",
  "version": "2.10.0",
  "tools": [
    {
      "name": "list_experiments",
      "description": "List all experiments in MLflow tracking server",
      "parameters": {
        "type": "object",
        "properties": {
          "view_type": {
            "type": "string",
            "enum": ["ACTIVE_ONLY", "DELETED_ONLY", "ALL"],
            "default": "ACTIVE_ONLY"
          }
        }
      },
      "output_schema": {
        "$ref": "schemas/v1.0/experiments-list.schema.json"
      }
    }
  ]
}
```

**Benefits:**

- AI agents discover MLflow capabilities without training data
- Schema changes are immediately visible
- No need for agents to memorize CLI syntax

**Reference:** InfoQ article recommends MCP adoption for all CLI tools.

---

## Implementation Roadmap

### Phase 1: Core AI Agent Support (2-4 weeks)

- [ ] Add `--format json` to all read operations
- [ ] Implement semantic exit codes
- [ ] Auto-disable prompts in non-TTY
- [ ] Respect `NO_COLOR` environment variable
- [ ] Structured error messages to stderr

**Validation:**

- Write test suite that uses MLflow CLI only via JSON output
- Test in CI environment (no TTY)
- Test piping output to `jq`

---

### Phase 2: Streaming and Progress (4-6 weeks)

- [ ] Implement NDJSON streaming for `mlflow run`
- [ ] Add `--no-progress` flag
- [ ] Version JSON output schema
- [ ] Add `--timeout` support

**Validation:**

- Test real-time metric streaming
- Verify immediate flush (no buffering)
- Test graceful shutdown

---

### Phase 3: Advanced Features (6-8 weeks)

- [ ] Field selection for JSON output
- [ ] `--dry-run` mode for destructive operations
- [ ] Watch mode for run monitoring
- [ ] JSON Schema documentation

**Validation:**

- Document all schemas
- Validate output in CI
- Test backward compatibility

---

### Phase 4: MCP Integration (Future)

- [ ] Define MCP descriptor for MLflow
- [ ] Publish schemas to registry
- [ ] Test with MCP-aware AI agents

---

## Testing Checklist

### AI Agent Compatibility

- [ ] All commands work without TTY
- [ ] All commands work with piped input/output
- [ ] No commands hang waiting for interactive input
- [ ] Exit codes are semantic and documented
- [ ] JSON output is valid and parseable
- [ ] JSON output is versioned
- [ ] Errors are structured (JSON to stderr)
- [ ] `NO_COLOR` is respected
- [ ] `--format json` is available on all read operations
- [ ] Long operations stream progress (NDJSON or periodic status)

### Human UX

- [ ] Pretty tables in TTY mode
- [ ] Color output in TTY mode (with `NO_COLOR` escape hatch)
- [ ] Helpful error messages
- [ ] Progress bars for long downloads (with `--no-progress` flag)
- [ ] Confirmation prompts for destructive actions (with `--yes` flag)

### Backward Compatibility

- [ ] Default behavior unchanged (no breaking changes)
- [ ] New flags are opt-in
- [ ] JSON schema changes follow semver
- [ ] Deprecations have warnings + migration path

---

## Example: Complete Command Reference

### Read Operations (Queries)

```bash
# Experiments
mlflow experiments list --format json
mlflow experiments list --format json --fields experiment_id,name,lifecycle_stage
mlflow experiments search --filter "name LIKE 'prod-%'" --format json

# Runs
mlflow runs list --experiment-id 1 --format json
mlflow runs search --filter "metrics.loss < 0.5" --format json --fields run_id,metrics.loss

# Models
mlflow models list --format json
mlflow models get --name my-model --version 1 --format json
```

### Write Operations (Mutations)

```bash
# Create
mlflow experiments create --name my-experiment --format json

# Delete (with confirmation)
mlflow experiments delete --experiment-id 1 --yes --format json

# Update
mlflow runs update --run-id abc123 --status FAILED --format json
```

### Long-Running Operations

```bash
# Training with streaming metrics
mlflow run --format json my-project/
# Output: NDJSON stream of metrics

# Server (background mode)
mlflow server start --format json
# Output: {"status": "started", "port": 5000, "pid": 12345}

# Watch run progress
mlflow runs watch --run-id abc123 --format json
# Output: NDJSON stream of status + metrics
```

---

## Rejected Patterns

### ❌ Interactive Menus

**Don't:**

```
? Select experiment:
  ❯ experiment-1
    experiment-2
    experiment-3
```

**Why:** Cannot be used by AI agents or in scripts.

**Alternative:** Use flags or accept JSON config file.

---

### ❌ Pager by Default

**Don't:**

```bash
mlflow experiments list  # Opens in less/more
```

**Why:** AI agents cannot interact with pagers.

**Alternative:**

- Auto-disable pager when stdout is not TTY
- Provide `--no-pager` flag
- Use `--format json` instead

---

### ❌ ANSI Art/Logos

**Don't:**

```
  __  __ _     _____ _
 |  \/  | |   |  ___| | _____      __
 | |\/| | |   | |_  | |/ _ \ \ /\ / /
 | |  | | |___|  _| | | (_) \ V  V /
 |_|  |_|_____|_|   |_|\___/ \_/\_/
```

**Why:** Wastes tokens, adds noise to output.

**Alternative:** Simple text header or no header in JSON mode.

---

## Summary

**For AI agents, MLflow CLI should:**

1. ✅ Output structured JSON with `--format json`
2. ✅ Stream progress as NDJSON for long operations
3. ✅ Use semantic exit codes
4. ✅ Auto-disable interactive features in non-TTY
5. ✅ Respect `NO_COLOR` and `--no-progress`
6. ✅ Emit structured errors to stderr
7. ✅ Version all JSON output schemas
8. ✅ Provide escape hatches (`--yes`, `--no-prompt`, etc.)

**Core principle:** Make CLI output a first-class API with the same stability guarantees as the Python API.

**Validation:** All changes should pass the "works in CI without TTY" test.

---

## References

1. "Keep the Terminal Relevant: Patterns for AI Agent Driven CLIs" - InfoQ
   - https://www.infoq.com/articles/ai-agent-cli/

2. GitHub CLI (`gh`) - Reference implementation
   - JSON output: `gh run list --json`
   - Field selection: `gh run list --json status,conclusion,name`

3. NO_COLOR standard
   - https://no-color.org/

4. JSON Schema
   - https://json-schema.org/

5. Model Context Protocol (MCP)
   - https://modelcontextprotocol.io/

---

## Appendix: Implementation Examples

### A1. CLI Framework Setup (Click)

```python
import click
import json
import sys

# Global options
@click.group()
@click.option('--format', type=click.Choice(['table', 'json']), default='table')
@click.option('--no-color', is_flag=True, envvar='NO_COLOR')
@click.pass_context
def cli(ctx, format, no_color):
    """MLflow CLI"""
    ctx.ensure_object(dict)
    ctx.obj['format'] = format
    ctx.obj['no_color'] = no_color

# Example command
@cli.command()
@click.option('--experiment-id', required=True)
@click.pass_context
def list_runs(ctx, experiment_id):
    """List runs in an experiment"""
    runs = get_runs(experiment_id)

    if ctx.obj['format'] == 'json':
        output = {
            "schema_version": "1.0",
            "type": "run_list",
            "runs": [run.to_dict() for run in runs]
        }
        print(json.dumps(output, indent=2))
    else:
        print_runs_table(runs, use_color=not ctx.obj['no_color'])
```

---

### A2. NDJSON Streaming Implementation

```python
def stream_run_metrics(run_id):
    """Stream run metrics as NDJSON"""
    import mlflow
    import time

    # Start event
    emit_event("start", run_id=run_id)

    last_metric_step = {}

    while True:
        run = mlflow.get_run(run_id)

        # Fetch and stream new metrics
        for metric_key in run.data.metrics.keys():
            history = mlflow.tracking.MlflowClient().get_metric_history(run_id, metric_key)

            for metric in history:
                if last_metric_step.get(metric_key, -1) < metric.step:
                    emit_event("metric",
                        run_id=run_id,
                        key=metric.key,
                        value=metric.value,
                        step=metric.step,
                        timestamp=metric.timestamp
                    )
                    last_metric_step[metric_key] = metric.step

        # Check completion
        if run.info.status in ["FINISHED", "FAILED", "KILLED"]:
            emit_event("complete", run_id=run_id, status=run.info.status)
            break

        time.sleep(1)

def emit_event(event_type, **kwargs):
    """Emit a single NDJSON event"""
    event = {"type": event_type, "timestamp": time.time(), **kwargs}
    print(json.dumps(event), flush=True)
```

---

### A3. Exit Code Implementation

```python
# Define in mlflow/cli/exit_codes.py
class ExitCode:
    SUCCESS = 0
    VALIDATION_ERROR = 1
    NETWORK_ERROR = 2
    AUTH_ERROR = 3
    NOT_FOUND = 4
    PERMISSION_ERROR = 5
    CONFIG_ERROR = 6
    INTERNAL_ERROR = 10

# Use in commands
from mlflow.cli.exit_codes import ExitCode

@cli.command()
def delete_experiment(experiment_id):
    try:
        mlflow.delete_experiment(experiment_id)
        sys.exit(ExitCode.SUCCESS)
    except mlflow.exceptions.MlflowException as e:
        if "Authentication" in str(e):
            print_error("AuthenticationError", str(e))
            sys.exit(ExitCode.AUTH_ERROR)
        elif "not found" in str(e):
            print_error("NotFoundError", str(e))
            sys.exit(ExitCode.NOT_FOUND)
        else:
            print_error("InternalError", str(e))
            sys.exit(ExitCode.INTERNAL_ERROR)
```

---

**Document Version:** 1.0
**Last Updated:** 2025-10-25
**Target Audience:** MLflow maintainers and contributors
