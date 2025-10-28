# AI-Friendly CLI Design Guidelines

**Purpose:** Comprehensive design guidelines for CLI tools optimized for AI coding agents (Claude Code, Copilot, etc.)  
**Based On:** Empirical testing of gh, uv, cargo + analysis of Claude Code interaction patterns + industry research  
**Target Audience:** CLI tool developers, ML platform engineers  
**Version:** 1.0 (2025-10-25)

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Core Principles](#core-principles)
3. [Output Format Design](#output-format-design)
4. [Error Handling](#error-handling)
5. [Command Discoverability](#command-discoverability)
6. [Automation-Friendly Patterns](#automation-friendly-patterns)
7. [Model Context Protocol (MCP) Integration](#model-context-protocol-mcp-integration)
8. [MLflow-Specific Recommendations](#mlflow-specific-recommendations)
9. [Testing Checklist](#testing-checklist)
10. [References](#references)

---

## Executive Summary

### What Makes a CLI AI-Friendly?

**Essential characteristics (based on empirical testing):**

1. **Structured Output** - JSON format available for all data-returning commands
2. **Clean Separation** - Results on stdout, logs/progress on stderr
3. **Semantic Exit Codes** - Programmatic error detection
4. **Structured Errors** - Parseable, actionable error messages
5. **Predictable Behavior** - Idempotent operations, stable APIs

### Best-in-Class Example: GitHub CLI (gh)

GitHub CLI scored highest across all AI-friendliness metrics:

- ✅ Clean JSON output (no mixed logs)
- ✅ Field selection (`--json field1,field2`)
- ✅ Inline filtering (`--jq`)
- ✅ Consistent naming (camelCase)
- ✅ All commands support `--json`
- ✅ Structured error messages

**Empirical evidence:** User has 200+ documented test cases with 100% JSON compatibility.

---

## Core Principles

### Principle 1: Machine-Readable First

**Rationale:**

> **From user's CLAUDE.md:** "Machine-Readable Priority: OpenAPI 3.1.0 specs, JSON Schema, YAML specifications take precedence over human documentation"

**Application to CLIs:**

- Every command that returns data MUST support `--format json`
- JSON output MUST be valid, parseable JSON
- JSON structure MUST be documented (ideally OpenAPI/JSON Schema)

**Example:**

```bash
# Human-readable (default)
mlflow runs list
# Run ID: abc123  Status: FINISHED  Accuracy: 0.95

# Machine-readable
mlflow runs list --format json
# [{"run_id": "abc123", "status": "FINISHED", "metrics": {"accuracy": 0.95}}]
```

---

### Principle 2: Treat Output as API Contract

**From research:**

> "Treat CLI output formats as stable API contracts, as breaking changes to structured outputs can disrupt all automation workflows."

**Guidelines:**

1. **Version output formats** - Use semantic versioning
2. **Never remove fields** - Only add (additive changes only)
3. **Document breaking changes** - CHANGELOG.md with migration guide
4. **Provide migration paths** - `--format json-v1`, `--format json-v2`

**Example:**

```bash
# Version 1.0
mlflow runs list --format json
# [{"id": "abc", "state": "done"}]

# Version 2.0 (breaking change - field renamed)
mlflow runs list --format json-v2
# [{"run_id": "abc", "status": "finished"}]

# Maintain v1 for backward compatibility
mlflow runs list --format json-v1
# [{"id": "abc", "state": "done"}]
```

---

### Principle 3: Separate Concerns (stdout vs stderr)

**Rule:**

- **stdout** = Data/results only (parseable)
- **stderr** = Logs, progress, warnings (human-readable)

**Implementation:**

```python
import sys
import json
import logging

# Configure logging to stderr
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)

def list_runs(format='table'):
    logging.info("Fetching runs from tracking server...")
    runs = get_runs()
    logging.info(f"Found {len(runs)} runs")

    if format == 'json':
        # Results to stdout
        print(json.dumps(runs), file=sys.stdout)
    else:
        # Table to stdout
        print_table(runs)
```

**Usage:**

```bash
# AI agent: ignore progress, parse JSON
mlflow runs list --format json 2>/dev/null | jq '.[] | .run_id'

# Human user: see progress
mlflow runs list --format json
# INFO: Fetching runs from tracking server...
# INFO: Found 42 runs
# [{"run_id": "abc123", ...}]
```

---

## Output Format Design

### JSON Structure Guidelines

#### 1. Consistent Field Naming

**Choose ONE convention:**

- **camelCase** (JavaScript-style): `{"runId": "abc", "createdAt": "2025-01-01"}`
- **snake_case** (Python-style): `{"run_id": "abc", "created_at": "2025-01-01"}`

**Never mix:**

```json
// ❌ BAD: Mixed naming
{"runId": "abc", "created_at": "2025-01-01"}

// ✅ GOOD: Consistent (snake_case)
{"run_id": "abc", "created_at": "2025-01-01"}
```

**Recommendation for MLflow:** Use `snake_case` (matches Python API)

---

#### 2. Field Selection Support

**Allow users to request specific fields:**

```bash
# Full output (all fields)
mlflow runs list --format json
# [{"run_id": "abc", "experiment_id": "1", "status": "FINISHED", "start_time": "...", ...}]

# Selective fields (faster, less verbose)
mlflow runs list --format json --fields run_id,status
# [{"run_id": "abc", "status": "FINISHED"}]
```

**Implementation:**

```python
@click.option('--fields', help='Comma-separated list of fields')
def list_runs(format, fields):
    runs = get_runs()

    if format == 'json':
        if fields:
            field_list = fields.split(',')
            runs = [{k: v for k, v in run.items() if k in field_list}
                    for run in runs]
        print(json.dumps(runs))
```

**Benefits:**

- Faster execution (less data transferred)
- Easier AI agent parsing (only relevant data)
- Bandwidth savings (important for large datasets)

---

#### 3. Nested vs Flat Structures

**Use nested objects for logical grouping:**

```json
// ✅ GOOD: Nested structure
{
  "run_id": "abc123",
  "status": "FINISHED",
  "metrics": {
    "accuracy": 0.95,
    "loss": 0.05
  },
  "params": {
    "learning_rate": 0.001,
    "batch_size": 32
  }
}

// ❌ BAD: Flat with prefixes
{
  "run_id": "abc123",
  "status": "FINISHED",
  "metric_accuracy": 0.95,
  "metric_loss": 0.05,
  "param_learning_rate": 0.001,
  "param_batch_size": 32
}
```

**Rationale:** Nested structure enables:

- `jq` filtering: `.metrics.accuracy`
- Namespace clarity
- Easier validation (JSON Schema)

---

#### 4. Arrays vs Objects

**For lists, use arrays:**

```json
// ✅ GOOD: Array of objects
[
  {"run_id": "abc", "status": "FINISHED"},
  {"run_id": "def", "status": "RUNNING"}
]

// ❌ BAD: Object with numeric keys
{
  "0": {"run_id": "abc", "status": "FINISHED"},
  "1": {"run_id": "def", "status": "RUNNING"}
}
```

---

#### 5. Timestamps

**Use ISO 8601 format:**

```json
{
  "created_at": "2025-10-25T14:30:00Z",
  "updated_at": "2025-10-25T15:45:00Z"
}
```

**Not:**

```json
// ❌ BAD: Unix epoch (not human-readable)
{"created_at": 1729867800}

// ❌ BAD: Ambiguous format
{"created_at": "10/25/2025 2:30 PM"}
```

---

#### 6. Null Handling

**Be explicit about missing values:**

```json
// ✅ GOOD: Explicit null
{"run_id": "abc", "end_time": null}

// ❌ BAD: Omit field (ambiguous)
{"run_id": "abc"}
```

---

### Inline Filtering (Advanced)

**GitHub CLI pattern: `--jq` flag**

```bash
# Filter with jq inline
gh issue list --json number,state --jq '.[] | select(.state=="OPEN")'

# MLflow equivalent (proposed)
mlflow runs list --format json --jq '.[] | select(.status=="FINISHED")'
```

**Implementation:**

```python
import subprocess
import json

@click.option('--jq', help='jq filter expression')
def list_runs(format, jq):
    runs = get_runs()
    output = json.dumps(runs)

    if jq:
        # Pipe through jq
        proc = subprocess.run(
            ['jq', jq],
            input=output.encode(),
            capture_output=True
        )
        print(proc.stdout.decode())
    else:
        print(output)
```

---

## Error Handling

### Structured Error Format

**Three-part format:**

1. **Prefix** - `error:`, `warning:`
2. **Message** - Specific, actionable
3. **Suggestion** - How to fix

**Example:**

```bash
error: experiment 'my-experiment' not found

  No experiment with name 'my-experiment' exists in the tracking server.

List available experiments with 'mlflow experiments list'
```

**Implementation:**

```python
import sys
import click

class CLIError(Exception):
    def __init__(self, message, suggestion=None):
        self.message = message
        self.suggestion = suggestion

def format_error(error):
    output = f"error: {error.message}\n"
    if error.suggestion:
        output += f"\n  {error.suggestion}\n"
    return output

@click.command()
def create_run(experiment_name):
    try:
        experiment = get_experiment_by_name(experiment_name)
        if not experiment:
            raise CLIError(
                f"experiment '{experiment_name}' not found",
                f"List available experiments with 'mlflow experiments list'"
            )
    except CLIError as e:
        click.echo(format_error(e), err=True)
        sys.exit(3)  # Resource not found
```

---

### Semantic Exit Codes

**Standard exit codes:**

```python
class ExitCodes:
    SUCCESS = 0              # Everything OK
    GENERAL_ERROR = 1        # Unspecified error
    INVALID_ARGUMENTS = 2    # Wrong usage (flags, args)
    RESOURCE_NOT_FOUND = 3   # Experiment, run, model not found
    PERMISSION_DENIED = 4    # Authentication/authorization failure
    CONNECTION_ERROR = 5     # Cannot reach tracking server
    TIMEOUT = 6              # Operation timed out
    CONFLICT = 7             # Resource already exists
```

**Usage:**

```python
if not run_exists(run_id):
    click.echo(f"error: run '{run_id}' not found", err=True)
    sys.exit(ExitCodes.RESOURCE_NOT_FOUND)
```

**AI agent can detect specific errors:**

```bash
mlflow runs delete abc123
EXIT_CODE=$?

if [ $EXIT_CODE -eq 3 ]; then
    echo "Run not found, nothing to delete"
elif [ $EXIT_CODE -eq 0 ]; then
    echo "Successfully deleted"
fi
```

---

### Error JSON Format (Advanced)

**For `--format json`, output errors as JSON:**

```bash
mlflow runs list --format json --experiment-id nonexistent
```

**Output to stdout:**

```json
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "experiment 'nonexistent' not found",
    "suggestion": "List available experiments with 'mlflow experiments list'"
  }
}
```

**Exit code:** Still non-zero (3)

**AI agent can parse:**

```python
result = subprocess.run(['mlflow', 'runs', 'list', '--format', 'json'],
                        capture_output=True)
data = json.loads(result.stdout)
if 'error' in data:
    print(f"Error: {data['error']['message']}")
```

---

## Command Discoverability

### Help Text Structure

**Recommended format:**

```
COMMAND_NAME - Brief description (one line)

USAGE
  command [subcommand] [flags]

DESCRIPTION
  Detailed explanation of what the command does.

COMMANDS (for commands with subcommands)
  subcommand1    Brief description
  subcommand2    Brief description

FLAGS
  --flag1 VALUE    Description
  --flag2          Description

EXAMPLES
  $ command example1
  $ command --flag1 value example2

SEE ALSO
  related-command1, related-command2
```

**Example:**

```bash
$ mlflow runs --help

Work with MLflow runs

USAGE
  mlflow runs <command> [flags]

DESCRIPTION
  Create, list, view, and delete MLflow runs. Runs represent executions of
  your ML code with specific parameters and metrics.

COMMANDS
  list       List runs in an experiment
  create     Create a new run
  delete     Delete a run
  describe   View run details

FLAGS
  --format FORMAT     Output format (table, json, csv) [default: table]
  --fields FIELDS     Comma-separated list of fields (for JSON/CSV)
  --quiet             Suppress progress messages

EXAMPLES
  # List all runs
  $ mlflow runs list --experiment-id 1

  # List runs as JSON
  $ mlflow runs list --experiment-id 1 --format json

  # List specific fields
  $ mlflow runs list --experiment-id 1 --format json --fields run_id,status

SEE ALSO
  mlflow experiments, mlflow models
```

---

### Command Aliases

**Provide short aliases for common commands:**

```bash
# Long form
cargo build
cargo test
cargo check

# Short aliases
cargo b
cargo t
cargo c
```

**For MLflow:**

```bash
# Proposed aliases
mlflow runs list      →  mlflow runs ls
mlflow experiments list  →  mlflow exp ls
mlflow models list    →  mlflow models ls
```

---

### Shell Completion

**Provide completion scripts for bash/zsh/fish:**

```bash
# Install completion
mlflow completion bash > /etc/bash_completion.d/mlflow

# Usage (with tab completion)
mlflow runs <TAB>
# Suggests: list, create, delete, describe
```

**Implementation (Click framework):**

```python
import click

@click.group()
def cli():
    pass

# Click automatically supports completion
# Generate with: _MLFLOW_COMPLETE=bash_source mlflow
```

---

## Automation-Friendly Patterns

### 1. Idempotency

**Make operations safe to retry:**

```bash
# ✅ GOOD: Idempotent
gh label create "bug" --color "d73a4a"
# First run: Creates label
# Second run: error: label 'bug' already exists (exit code 7)

# Proposed for MLflow
mlflow experiments create --name "my-experiment"
# First run: Creates experiment, returns experiment_id
# Second run: Returns existing experiment_id (exit code 0)
```

**Implementation:**

```python
def create_experiment(name):
    existing = get_experiment_by_name(name)
    if existing:
        click.echo(f"Experiment '{name}' already exists (id: {existing.id})")
        click.echo(json.dumps({"experiment_id": existing.id}))
        return  # Exit 0 (success)

    experiment = create_new_experiment(name)
    click.echo(json.dumps({"experiment_id": experiment.id}))
```

---

### 2. Quiet Mode

**Suppress progress for scripts:**

```bash
# Normal (progress messages)
mlflow runs list
# INFO: Fetching runs...
# INFO: Found 42 runs
# [table]

# Quiet mode (no progress)
mlflow runs list --quiet
# [table only]
```

**Implementation:**

```python
@click.option('--quiet', '-q', is_flag=True)
def list_runs(quiet):
    if not quiet:
        logging.info("Fetching runs...")

    runs = get_runs()

    if not quiet:
        logging.info(f"Found {len(runs)} runs")

    print_table(runs)
```

---

### 3. Piping Support

**Design for Unix pipelines:**

```bash
# Extract run IDs, filter, delete
mlflow runs list --format json --fields run_id | \
  jq -r '.[] | .run_id' | \
  while read run_id; do
    mlflow runs delete "$run_id"
  done
```

**Requirements:**

- Clean stdout (no logs)
- One item per line (for text) OR valid JSON (for JSON)
- No interactive prompts (use `--yes` flag)

---

### 4. Environment Variables

**Support configuration via environment:**

```bash
# Explicit flag
mlflow runs list --tracking-uri http://localhost:5000

# Environment variable
export MLFLOW_TRACKING_URI=http://localhost:5000
mlflow runs list
```

**Priority (highest to lowest):**

1. Command-line flags
2. Environment variables
3. Config file
4. Defaults

---

### 5. Non-Interactive Mode

**Never prompt in automated contexts:**

```bash
# ❌ BAD: Prompts for confirmation
mlflow runs delete abc123
# Are you sure? [y/N]:

# ✅ GOOD: Flag to skip prompt
mlflow runs delete abc123 --yes

# ✅ GOOD: Detect non-interactive TTY
if ! [ -t 0 ]; then
    # stdin is not a terminal, assume --yes
fi
```

**Implementation:**

```python
import sys

@click.option('--yes', '-y', is_flag=True, help='Skip confirmation')
def delete_run(run_id, yes):
    if not yes and sys.stdin.isatty():
        if not click.confirm(f"Delete run {run_id}?"):
            return

    delete_run_by_id(run_id)
```

---

## Model Context Protocol (MCP) Integration

### What is MCP?

**From research:**

> "MCP represents one of the most significant ways LLM-driven AI agents can integrate with custom CLIs, allowing agents to discover capabilities dynamically and execute CLIs through a constrained and versioned schema."

**MCP enables:**

- Dynamic capability discovery (AI agents learn what CLI can do)
- Versioned schemas (stable API contracts)
- Constrained execution (safety)
- Cross-tool integration (compose tools)

---

### MCP Server for MLflow (Proposed)

**Add MCP server command:**

```bash
mlflow serve-mcp
```

**MCP schema (JSON):**

```json
{
  "schemaVersion": "2024-11-05",
  "capabilities": {
    "tools": {}
  },
  "tools": [
    {
      "name": "mlflow_list_runs",
      "description": "List MLflow runs with optional filtering",
      "inputSchema": {
        "type": "object",
        "properties": {
          "experiment_id": {
            "type": "string",
            "description": "ID of the experiment"
          },
          "filter": {
            "type": "string",
            "description": "SQL-like filter expression"
          },
          "max_results": {
            "type": "integer",
            "default": 100
          }
        },
        "required": ["experiment_id"]
      }
    },
    {
      "name": "mlflow_get_run",
      "description": "Get details of a specific run",
      "inputSchema": {
        "type": "object",
        "properties": {
          "run_id": {
            "type": "string",
            "description": "ID of the run"
          }
        },
        "required": ["run_id"]
      }
    },
    {
      "name": "mlflow_create_run",
      "description": "Create a new MLflow run",
      "inputSchema": {
        "type": "object",
        "properties": {
          "experiment_id": { "type": "string" },
          "run_name": { "type": "string" },
          "tags": {
            "type": "object",
            "additionalProperties": { "type": "string" }
          }
        },
        "required": ["experiment_id"]
      }
    }
  ]
}
```

**Claude Code integration:**

```json
{
  "mcpServers": {
    "mlflow": {
      "command": "mlflow",
      "args": ["serve-mcp"],
      "env": {
        "MLFLOW_TRACKING_URI": "http://localhost:5000"
      }
    }
  }
}
```

**AI agent can now:**

```
Claude: List all finished runs from experiment 1

[Internally calls: mlflow_list_runs with filter="status='FINISHED'"]

Claude: The following runs are finished:
- abc123 (accuracy: 0.95)
- def456 (accuracy: 0.92)
```

---

### Benefits of MCP

1. **Discoverability** - AI agents learn capabilities automatically
2. **Type safety** - JSON Schema validation
3. **Versioning** - Schema changes tracked
4. **Composability** - Combine with other MCP tools
5. **Security** - Constrained, auditable execution

---

## MLflow-Specific Recommendations

### Priority 1: Add `--format json` to All Commands

**Commands to update:**

```bash
# Experiments
mlflow experiments list --format json
mlflow experiments create --format json ...
mlflow experiments delete --format json ...

# Runs
mlflow runs list --format json
mlflow runs create --format json ...
mlflow runs delete --format json ...

# Models
mlflow models list --format json
mlflow models serve --format json ...  # returns status JSON
```

**Implementation checklist:**

- [ ] Add `--format` option to all commands
- [ ] Support `table`, `json`, `csv` formats
- [ ] Add `--fields` for field selection
- [ ] Document JSON schema for each command
- [ ] Add tests for JSON output

---

### Priority 2: Separate Logs from Output

**Current issue:**

```bash
mlflow models serve --model-uri ...
# [INFO] Starting server...
# [INFO] Listening on port 5000
# [INFO] Model loaded
# ... (logs mixed with server output)
```

**Recommended:**

```bash
mlflow models serve --model-uri ... 2> server.log
# Logs go to stderr (server.log)

mlflow models serve --model-uri ... --format json
# {"status": "ready", "port": 5000, "model_uri": "..."} [to stdout]
```

**Implementation:**

```python
import logging
logging.basicConfig(stream=sys.stderr)
```

---

### Priority 3: Structured Errors with Suggestions

**Current:**

```bash
mlflow runs list --experiment-id nonexistent
# ERROR: Experiment not found
```

**Recommended:**

```bash
mlflow runs list --experiment-id nonexistent
# error: experiment 'nonexistent' not found
#
#   No experiment with ID 'nonexistent' exists in the tracking server.
#
# List available experiments with 'mlflow experiments list'
```

---

### Priority 4: Semantic Exit Codes

**Document and implement:**

```python
# mlflow/cli/exit_codes.py
class ExitCodes:
    SUCCESS = 0
    GENERAL_ERROR = 1
    INVALID_ARGUMENTS = 2
    RESOURCE_NOT_FOUND = 3
    PERMISSION_DENIED = 4
    CONNECTION_ERROR = 5
    TIMEOUT = 6
    CONFLICT = 7
```

**Usage:**

```python
from mlflow.cli.exit_codes import ExitCodes

if not experiment_exists(id):
    sys.exit(ExitCodes.RESOURCE_NOT_FOUND)
```

---

### Priority 5: Add `--quiet` Flag

**Suppress progress for automation:**

```bash
mlflow runs list --quiet --format json | jq '.[] | .run_id'
```

---

### Priority 6: Idempotent Operations

**Make these idempotent:**

```bash
# Create experiment (return existing if exists)
mlflow experiments create --name "experiment-1"

# Create run (allow duplicate names, but return existing if same params?)
# This is more complex - may need --idempotency-key flag
```

---

### Priority 7: MCP Server

**Add MCP server:**

```bash
mlflow serve-mcp
# Starts MCP server on stdio
# Exposes MLflow operations to AI agents
```

**Schema coverage:**

- Experiments: list, create, get, delete
- Runs: list, create, get, delete, update
- Models: list, get, register
- Metrics: log, get

---

### Priority 8: AGENTS.md

**Create `/AGENTS.md` in MLflow repo:**

````markdown
# For AI Agents

## MLflow CLI Overview

MLflow CLI provides commands for managing experiments, runs, and models.

## JSON Output

All commands support `--format json` for structured output:

```bash
mlflow runs list --format json --fields run_id,status
```
````

## Common Workflows

### List All Finished Runs

```bash
mlflow runs list --format json | jq '.[] | select(.status=="FINISHED")'
```

### Get Run Metrics

```bash
mlflow runs describe <run-id> --format json | jq '.metrics'
```

## Error Handling

Exit codes:

- 0: Success
- 3: Resource not found
- 5: Connection error

## See Also

- Full documentation: https://mlflow.org/docs/latest/cli.html
- Python API: https://mlflow.org/docs/latest/python_api/

````

---

## Testing Checklist

### Automated Tests

```python
# tests/test_cli_json.py

def test_runs_list_json_format():
    """Test that runs list outputs valid JSON."""
    result = subprocess.run(
        ['mlflow', 'runs', 'list', '--format', 'json'],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0
    data = json.loads(result.stdout)  # Should not raise
    assert isinstance(data, list)

def test_runs_list_field_selection():
    """Test field selection works."""
    result = subprocess.run(
        ['mlflow', 'runs', 'list', '--format', 'json', '--fields', 'run_id,status'],
        capture_output=True,
        text=True
    )
    data = json.loads(result.stdout)
    for run in data:
        assert set(run.keys()) == {'run_id', 'status'}

def test_error_exit_code():
    """Test that errors return non-zero exit code."""
    result = subprocess.run(
        ['mlflow', 'runs', 'list', '--experiment-id', 'nonexistent'],
        capture_output=True
    )
    assert result.returncode == 3  # RESOURCE_NOT_FOUND

def test_quiet_mode_no_logs():
    """Test that quiet mode suppresses logs."""
    result = subprocess.run(
        ['mlflow', 'runs', 'list', '--quiet', '--format', 'json'],
        capture_output=True,
        text=True
    )
    # Should only contain JSON, no "INFO:" messages
    assert 'INFO' not in result.stderr
    assert json.loads(result.stdout)  # Valid JSON

def test_idempotent_create():
    """Test that create operations are idempotent."""
    name = "test-experiment"

    # First create
    result1 = subprocess.run(
        ['mlflow', 'experiments', 'create', '--name', name, '--format', 'json'],
        capture_output=True,
        text=True
    )
    assert result1.returncode == 0
    exp_id_1 = json.loads(result1.stdout)['experiment_id']

    # Second create (should return same ID)
    result2 = subprocess.run(
        ['mlflow', 'experiments', 'create', '--name', name, '--format', 'json'],
        capture_output=True,
        text=True
    )
    assert result2.returncode == 0
    exp_id_2 = json.loads(result2.stdout)['experiment_id']

    assert exp_id_1 == exp_id_2
````

---

### Manual Testing

**Checklist:**

- [ ] All commands support `--format json`
- [ ] JSON output is valid (test with `jq`)
- [ ] Logs go to stderr, results to stdout
- [ ] `--quiet` suppresses all logs
- [ ] `--fields` filters fields correctly
- [ ] Error messages have prefix + message + suggestion
- [ ] Exit codes are semantic (not all 1)
- [ ] Help text includes examples
- [ ] Operations are idempotent where appropriate
- [ ] No interactive prompts in CI (use `--yes`)

**Test with AI agent:**

```bash
# Can AI agent parse this?
mlflow runs list --format json --quiet 2>/dev/null | jq -r '.[0].run_id'

# Can AI agent detect errors?
mlflow runs delete nonexistent --format json
echo $?  # Should be 3 (RESOURCE_NOT_FOUND)
```

---

## References

### Empirical Testing

1. **GitHub CLI (gh)** - /tmp/mlflow-cli-ai-agent-research/gh-\*-output.txt
2. **uv** - /tmp/mlflow-cli-ai-agent-research/uv-\*-output.txt
3. **cargo** - Command help output

### Documentation

4. **User's CLAUDE.md** - Machine-readable priority, tool preferences
5. **Claude Code Best Practices** - Anthropic Engineering
6. **Model Context Protocol** - https://modelcontextprotocol.io/
7. **InfoQ: AI Agent Driven CLIs** - https://www.infoq.com/articles/ai-agent-cli/

### Related Work

8. **GitHub CLI documentation** - https://cli.github.com/manual/
9. **Click framework** - https://click.palletsprojects.com/ (Python CLI library)
10. **JSON Schema** - https://json-schema.org/

---

## Appendix: Implementation Roadmap

### Phase 1: Essential (3-4 weeks)

- [ ] Add `--format json` to all commands
- [ ] Separate logs (stderr) from output (stdout)
- [ ] Implement semantic exit codes
- [ ] Add `--quiet` flag

### Phase 2: Recommended (4-6 weeks)

- [ ] Add `--fields` for field selection
- [ ] Structured error messages with suggestions
- [ ] Improve help text with examples
- [ ] Make operations idempotent

### Phase 3: Advanced (8-12 weeks)

- [ ] Implement MCP server (`mlflow serve-mcp`)
- [ ] Add `--jq` inline filtering
- [ ] Shell completion scripts
- [ ] Create AGENTS.md

### Phase 4: Polish (ongoing)

- [ ] Comprehensive test suite
- [ ] JSON Schema documentation
- [ ] Migration guide for breaking changes
- [ ] Performance optimization

---

**Document Version:** 1.0  
**Last Updated:** 2025-10-25  
**Authors:** Research from Claude Code interaction patterns and empirical CLI testing  
**License:** Public domain (design patterns)
