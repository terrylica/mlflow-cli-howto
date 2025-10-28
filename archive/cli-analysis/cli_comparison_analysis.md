# CLI Tools for AI Agents: Comparative Analysis

## Empirical Testing Results

### 1. GitHub CLI (gh)

**JSON Output:**

```bash
gh issue list --json number,title,state,labels
```

Output: Clean, single-line JSON array

```json
[{ "labels": [], "number": 1050, "state": "OPEN", "title": "..." }]
```

**Human Output:**

```bash
gh issue list
```

Output: Tab-separated columns

```
1050	OPEN	The memory example...		2025-10-22T08:15:00Z
```

**AI-Friendly Characteristics:**

- ✅ Clean JSON output (no mixed output)
- ✅ Consistent field naming (camelCase)
- ✅ `--json` flag for structured output
- ✅ `--jq` flag for inline filtering
- ✅ Nested objects for complex data (labels array)
- ✅ Predictable error messages (GraphQL format)
- ✅ All commands support JSON output

**Error Format:**

```
GraphQL: Could not resolve to a Repository with the name 'nonexistent/repo'. (repository)
```

- Clear error prefix
- Specific error message
- Context in parentheses

---

### 2. uv (Python package manager)

**JSON Output:**

```bash
uv pip list --format json
```

Output: Mixed with DEBUG lines

```
DEBUG uv 0.7.13 (62ed17b23 2025-06-12)
DEBUG Checking for Python interpreter...
Using Python 3.13.6 environment at: ...
[{"name":"asttokens","version":"3.0.0"},...]
```

**AI-Friendly Characteristics:**

- ⚠️ JSON output mixed with DEBUG/status messages
- ✅ Consistent field naming (lowercase)
- ✅ `--format json` flag
- ⚠️ Requires filtering non-JSON lines
- ✅ Simple flat structure
- ✅ Detailed error messages with suggestions
- ⚠️ Not all commands support JSON output

**Error Format:**

```
error: The interpreter at /path is externally managed

  This Python installation is managed by uv and should not be modified.

Consider creating a virtual environment with `uv venv`.
```

- Clear error prefix
- Explanation with indentation
- Actionable suggestion

**Parsing Workaround:**

```bash
uv pip list --format json | grep -v "^DEBUG" | grep -v "^Using Python"
```

---

### 3. cargo (Rust package manager)

**Help Output:**

```bash
cargo --help
```

Output: Structured, informative

```
Rust's package manager

Usage: cargo [+toolchain] [OPTIONS] [COMMAND]

Options:
  -V, --version                  Print version info and exit
  -v, --verbose...               Use verbose output
  ...

Commands:
    build, b    Compile the current package
    test, t     Run the tests
    ...
```

**AI-Friendly Characteristics:**

- ✅ Clear command aliases (build, b)
- ✅ Consistent option format
- ✅ Detailed help text
- ✅ `--message-format json` for build output
- ❌ No universal JSON output for all commands
- ✅ Excellent error messages (compiler-level detail)

**Error Format:**

```
error: manifest path `/nonexistent/Cargo.toml` does not exist
```

- Clear error prefix
- Specific file path
- Actionable (knows what's missing)

---

## Key Patterns for AI-Friendly CLI Tools

### 1. Output Formats

#### Best Practice: Separate Channels

```bash
# ✅ BEST: JSON on stdout, status on stderr
gh issue list --json number,title 2> /dev/null

# ⚠️  ACCEPTABLE: Filterable mixed output
uv pip list --format json | grep -v "^DEBUG"

# ❌ POOR: No structured output option
some-tool list  # only human-readable
```

#### Best Practice: Consistent JSON Structure

```json
// ✅ BEST: Consistent field naming (camelCase or snake_case)
{"issueNumber": 123, "createdAt": "2025-01-01"}

// ⚠️  ACCEPTABLE: Mixed but documented
{"issue_number": 123, "createdAt": "2025-01-01"}

// ❌ POOR: Inconsistent naming
{"IssueNum": 123, "created_time": "2025-01-01"}
```

### 2. Error Messages

#### Best Practice: Structured Errors

```bash
# ✅ BEST: Prefix + specific message + context
error: required flag 'owner' not set

# ✅ GOOD: Multi-line with suggestions
error: authentication failed

  You are not authenticated with GitHub.

Run 'gh auth login' to authenticate.

# ❌ POOR: Vague error
Error: something went wrong
```

#### Best Practice: Exit Codes

```bash
0   - Success
1   - General error
2   - Misuse (wrong arguments)
3   - Resource not found
4   - Permission denied
126 - Command cannot execute
127 - Command not found
```

### 3. Progress Indicators

#### Best Practice: Separate Streams

```bash
# ✅ BEST: Progress on stderr, results on stdout
command --json > results.json 2> progress.log

# ⚠️  ACCEPTABLE: Silent mode flag
command --json --quiet

# ❌ POOR: Mixed progress and output
command --json  # mixes progress bars with JSON
```

### 4. Command Discoverability

#### Best Practice: Help Text Structure

```
TOOL help output should include:
1. Brief description (1 line)
2. Usage pattern
3. Common flags/options with descriptions
4. Subcommands with brief descriptions
5. Examples section
6. See also / learn more links
```

Example:

```bash
$ gh issue --help

Work with GitHub issues.

USAGE
  gh issue <command> [flags]

CORE COMMANDS
  create:     Create a new issue
  list:       List issues
  view:       View an issue

FLAGS
  --json fields    Output JSON with specified fields
  --jq expr        Filter JSON with jq expression

EXAMPLES
  $ gh issue list --label bug --state open
  $ gh issue view 123 --json title,body
```

### 5. Idempotency

#### Best Practice: Predictable Behavior

```bash
# ✅ BEST: Idempotent operations
gh label create "bug" --color "d73a4a"  # Safe to run multiple times

# ⚠️  ACCEPTABLE: Clear error on duplicate
gh label create "bug" --color "d73a4a"
# error: label 'bug' already exists

# ❌ POOR: Silently creates duplicates
some-tool create bug  # creates bug, bug-2, bug-3...
```

### 6. Field Selection

#### Best Practice: Explicit Field Selection

```bash
# ✅ BEST: Request specific fields
gh issue list --json number,title,state

# ⚠️  ACCEPTABLE: Full output with filtering
gh issue list --json | jq '.[] | {number, title}'

# ❌ POOR: Always returns all fields (slow, verbose)
```

---

## Recommendations for MLflow CLI

### Priority 1: Add `--format json` Flag

**Current State:**

```bash
mlflow runs list
# Human-readable table output
```

**Recommended:**

```bash
mlflow runs list --format json
# [{"run_id": "...", "experiment_id": "...", "status": "FINISHED"}]

mlflow runs list --format json --fields run_id,status
# Selective fields
```

**Implementation Pattern:**

```python
@click.option('--format', type=click.Choice(['table', 'json', 'csv']),
              default='table', help='Output format')
@click.option('--fields', help='Comma-separated list of fields (for JSON/CSV)')
def list_runs(format, fields):
    runs = get_runs()
    if format == 'json':
        if fields:
            field_list = fields.split(',')
            runs = [{k: v for k, v in run.items() if k in field_list}
                    for run in runs]
        click.echo(json.dumps(runs))
    elif format == 'table':
        # existing table output
```

### Priority 2: Separate Progress from Output

**Current State:**

```bash
mlflow models serve --model-uri ...
# Logs mixed with startup info
```

**Recommended:**

```bash
# Progress/logs to stderr
INFO: Starting model server... [to stderr]
INFO: Listening on port 5000 [to stderr]

# Status to stdout (JSON)
{"status": "ready", "port": 5000, "model_uri": "..."} [to stdout]
```

**Implementation:**

```python
import sys
import logging

# Configure logging to stderr
logging.basicConfig(stream=sys.stderr, level=logging.INFO)

# Output results to stdout
def output_result(data):
    print(json.dumps(data), file=sys.stdout)
```

### Priority 3: Consistent Error Messages

**Recommended Error Format:**

```bash
error: <specific problem>

  <explanation with context>

<actionable suggestion>

Example:
error: experiment 'my-experiment' not found

  No experiment with name 'my-experiment' exists in the tracking server.

List available experiments with 'mlflow experiments list'
```

### Priority 4: Structured Exit Codes

```python
class ExitCodes:
    SUCCESS = 0
    GENERAL_ERROR = 1
    INVALID_ARGUMENTS = 2
    RESOURCE_NOT_FOUND = 3
    PERMISSION_DENIED = 4
    CONNECTION_ERROR = 5

# Usage
if not experiment_exists(name):
    click.echo("error: experiment not found", err=True)
    sys.exit(ExitCodes.RESOURCE_NOT_FOUND)
```

### Priority 5: Add `--quiet` Flag

```bash
# Normal (human-friendly progress)
mlflow runs list
# INFO: Fetching runs...
# INFO: Found 42 runs

# Quiet mode (clean output)
mlflow runs list --quiet
# Just the table/JSON, no progress messages
```

**Implementation:**

```python
@click.option('--quiet', is_flag=True, help='Suppress progress messages')
def list_runs(quiet):
    if not quiet:
        click.echo("INFO: Fetching runs...", err=True)

    runs = get_runs()

    if not quiet:
        click.echo(f"INFO: Found {len(runs)} runs", err=True)

    output_runs(runs)
```

---

## Testing Checklist for AI-Friendly CLI

```bash
# 1. JSON output parsing
✅ Output is valid JSON
✅ No mixed output (logs, progress bars)
✅ Consistent field naming
✅ Handles empty results gracefully

# 2. Error handling
✅ Errors go to stderr
✅ Non-zero exit codes on failure
✅ Specific error messages
✅ Actionable suggestions

# 3. Automation-friendly
✅ Idempotent operations where appropriate
✅ Predictable output format
✅ Field selection support
✅ Quiet mode available

# 4. Documentation
✅ Help text follows consistent format
✅ Examples included in help
✅ All flags documented
✅ Exit codes documented
```

---

## Empirical Comparison Summary

| Feature                 | gh CLI             | uv          | cargo        | Recommended for MLflow         |
| ----------------------- | ------------------ | ----------- | ------------ | ------------------------------ |
| **JSON Output**         | ✅ Clean           | ⚠️ Mixed    | ⚠️ Partial   | ✅ `--format json`             |
| **Field Selection**     | ✅ `--json fields` | ❌ No       | ❌ No        | ✅ `--fields`                  |
| **Error Format**        | ✅ Structured      | ✅ Detailed | ✅ Excellent | ✅ Multi-line with suggestions |
| **Exit Codes**          | ✅ Semantic        | ✅ Semantic | ✅ Semantic  | ✅ Document codes              |
| **Progress Separation** | ✅ Stderr          | ⚠️ Mixed    | ✅ Stderr    | ✅ Use stderr                  |
| **Quiet Mode**          | ✅ Yes             | ❌ No       | ✅ `--quiet` | ✅ Add flag                    |
| **Help Quality**        | ✅ Excellent       | ✅ Good     | ✅ Excellent | ✅ Add examples                |
| **Idempotency**         | ✅ Yes             | ✅ Yes      | ✅ Yes       | ✅ Check operations            |

**Winner: GitHub CLI (gh)** - Best overall AI agent experience
