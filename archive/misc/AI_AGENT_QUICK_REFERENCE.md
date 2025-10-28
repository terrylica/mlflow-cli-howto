# Quick Reference: AI Agent-Friendly CLI Patterns

**Version:** 1.0
**Date:** 2025-10-25

---

## TL;DR: The Golden Rules

1. **Streams beat blocking** - Use NDJSON for long operations
2. **JSON is the API** - Treat `--format json` output as versioned API contract
3. **Exit codes matter** - Use semantic codes (not just 0/1)
4. **TTY detection is mandatory** - Auto-disable human features when piped
5. **Escape hatches are required** - Every interactive feature needs `--no-X` flag

---

## Pattern Comparison: Human vs AI Agent

| Feature           | Human (TTY)   | AI Agent (Non-TTY) | Implementation                     |
| ----------------- | ------------- | ------------------ | ---------------------------------- |
| **Output Format** | Pretty tables | JSON               | Auto-detect TTY or `--format json` |
| **Colors**        | ANSI colors   | Plain text         | Respect `NO_COLOR` env var         |
| **Progress**      | Animated bars | NDJSON events      | `--no-progress` flag               |
| **Errors**        | Colored text  | JSON to stderr     | Always emit structured errors      |
| **Prompts**       | Interactive   | Auto-confirm       | `--yes` flag or TTY detection      |
| **Long Output**   | Pager (less)  | Stream all         | Auto-disable pager if not TTY      |

---

## 1. Output Formats

### ✅ AI-OPTIMAL: NDJSON Streaming

**Use for:** Long-running operations, training, server logs

```bash
mlflow run --format json my-project/
```

**Output:**

```json
{"type": "start", "run_id": "abc123", "timestamp": 1635789000}
{"type": "metric", "key": "loss", "value": 0.52, "step": 1, "timestamp": 1635789001}
{"type": "metric", "key": "loss", "value": 0.41, "step": 2, "timestamp": 1635789002}
{"type": "complete", "run_id": "abc123", "status": "FINISHED"}
```

**Parsing:**

```python
import json
for line in process.stdout:
    event = json.loads(line)
    if event['type'] == 'metric':
        print(f"Step {event['step']}: {event['key']} = {event['value']}")
```

---

### ✅ AI-FRIENDLY: Structured JSON

**Use for:** Queries, status checks, list operations

```bash
mlflow experiments list --format json
```

**Output:**

```json
{
  "schema_version": "1.0",
  "experiments": [
    {
      "experiment_id": "1",
      "name": "my-experiment",
      "lifecycle_stage": "active"
    }
  ]
}
```

**Parsing:**

```python
import json
import subprocess

result = subprocess.run(
    ['mlflow', 'experiments', 'list', '--format', 'json'],
    capture_output=True,
    text=True
)
data = json.loads(result.stdout)
for exp in data['experiments']:
    print(exp['name'])
```

---

### ⚠️ AI-NEUTRAL: Line-by-Line Text

**Use for:** Simple logging, when JSON is overkill

```bash
mlflow server start
```

**Output:**

```
[2025-10-25 10:00:00] Starting MLflow tracking server...
[2025-10-25 10:00:01] Server listening on http://0.0.0.0:5000
[2025-10-25 10:00:01] Ready to accept requests
```

**Requirements:**

- Consistent format (timestamps, structure)
- One event per line
- No color codes (respect `NO_COLOR`)
- Provide `--format json` alternative

---

### ❌ AI-HOSTILE: Progress Bars

**Avoid for AI agents:**

```
[████████████--------------------] 40% | 400/1000 [00:20<00:30, 20.00it/s]
```

**Problems:**

- Overwrites same line
- Only final state visible when buffered
- Wastes tokens

**Solution:**

```bash
mlflow artifacts download --run-id abc123 --no-progress
```

Or emit periodic NDJSON events:

```json
{ "type": "progress", "percent": 40, "items": 400, "total": 1000 }
```

---

## 2. Exit Codes

### Semantic Exit Code Table

| Code | Meaning          | Retry?                | Example                       |
| ---- | ---------------- | --------------------- | ----------------------------- |
| 0    | Success          | N/A                   | Operation completed           |
| 1    | Validation error | Yes (fix input)       | Invalid argument format       |
| 2    | Network error    | Yes (with backoff)    | Timeout, connection refused   |
| 3    | Auth error       | No (need credentials) | Expired token, no permissions |
| 4    | Not found        | No (wrong ID)         | Experiment/run doesn't exist  |
| 5    | Permission error | No (access denied)    | Insufficient permissions      |
| 6    | Config error     | No (fix config)       | Invalid MLflow config file    |
| 10   | Internal error   | No (report bug)       | MLflow internal exception     |

### Implementation

```python
class ExitCode:
    SUCCESS = 0
    VALIDATION_ERROR = 1
    NETWORK_ERROR = 2
    AUTH_ERROR = 3
    NOT_FOUND = 4
    PERMISSION_ERROR = 5
    CONFIG_ERROR = 6
    INTERNAL_ERROR = 10

# Usage
try:
    result = perform_operation()
    sys.exit(ExitCode.SUCCESS)
except ValidationError as e:
    print_error("ValidationError", str(e), retryable=True)
    sys.exit(ExitCode.VALIDATION_ERROR)
```

### Testing Exit Codes

```bash
# Shell
mlflow run invalid-project
echo $?  # Should be 1 (validation error)

# Python
result = subprocess.run(['mlflow', 'run', 'invalid-project'])
assert result.returncode == 1
```

---

## 3. Error Handling

### Structured Errors (JSON to stderr)

**Good:**

```json
{
  "error": "Authentication failed",
  "error_type": "AuthenticationError",
  "retryable": false,
  "timestamp": 1635789042,
  "suggestion": "Run 'mlflow auth login' to authenticate"
}
```

**Bad:**

```
Error: Authentication failed. Please authenticate.
```

### Implementation

```python
def print_error(error_type, message, retryable=False, details=None):
    error = {
        "error": message,
        "error_type": error_type,
        "retryable": retryable,
        "timestamp": int(time.time())
    }
    if details:
        error["details"] = details

    print(json.dumps(error), file=sys.stderr, flush=True)
```

### Parsing Errors

```python
result = subprocess.run(
    ['mlflow', 'experiments', 'delete', '--experiment-id', '999'],
    capture_output=True,
    text=True
)

if result.returncode != 0:
    error = json.loads(result.stderr)
    if error['retryable']:
        print(f"Retrying after error: {error['error']}")
    else:
        print(f"Fatal error: {error['error']}")
```

---

## 4. Interactive Features

### Prompts

**Bad (blocks AI agents):**

```python
confirm = input("Delete experiment? (y/N): ")
```

**Good (with escape hatch):**

```python
def should_prompt():
    if '--yes' in sys.argv:
        return False
    if os.getenv('CI') or os.getenv('MLFLOW_ASSUME_YES'):
        return False
    if not sys.stdin.isatty():
        return False
    return True

if should_prompt():
    confirm = input("Delete experiment? (y/N): ")
else:
    confirm = 'y'  # Auto-confirm
```

**Usage:**

```bash
# AI agent or script
mlflow experiments delete --experiment-id 1 --yes

# Or environment variable
export MLFLOW_ASSUME_YES=1
mlflow experiments delete --experiment-id 1
```

---

### Progress Indicators

**Bad (overwrites line):**

```python
for i in range(100):
    print(f'\r[{"="*i}{" "*(100-i)}] {i}%', end='', flush=True)
```

**Good (NDJSON events):**

```python
for i in range(0, 101, 10):
    print(json.dumps({
        "type": "progress",
        "percent": i,
        "timestamp": time.time()
    }), flush=True)
```

**Or simple text (no overwrites):**

```python
for i in range(0, 101, 10):
    print(f"[{time.time()}] Progress: {i}%")
```

---

## 5. TTY Detection

### Auto-Adjust Output Format

```python
import sys

def get_output_format():
    """Determine appropriate output format"""
    # Explicit flag takes precedence
    if '--format' in sys.argv:
        return parse_format_flag()

    # Auto-detect based on environment
    if not sys.stdout.isatty():
        return 'json'  # Piped/redirected → JSON
    else:
        return 'table'  # TTY → human-friendly
```

### Disable Color in Non-TTY

```python
import os

def should_use_color():
    # Explicit flag
    if '--no-color' in sys.argv:
        return False

    # NO_COLOR standard
    if os.getenv('NO_COLOR'):
        return False

    # Not a TTY
    if not sys.stdout.isatty():
        return False

    return True
```

---

## 6. Streaming Best Practices

### Immediate Flush

**Required for streaming:**

```python
import sys

print(json.dumps(event), flush=True)  # ✅ Immediate
print(json.dumps(event))              # ❌ Buffered
```

### Event Schema

```python
# Base event structure
{
    "type": "metric",           # Event type
    "timestamp": 1635789042,    # Unix timestamp
    "schema_version": "1.0"     # Schema version
}

# Specific event types
{"type": "start", "run_id": "abc123", ...}
{"type": "progress", "step": 5, ...}
{"type": "metric", "key": "loss", "value": 0.5, "step": 5, ...}
{"type": "complete", "status": "FINISHED", ...}
{"type": "error", "error": "...", ...}
```

### Graceful Shutdown

```python
import signal

def handle_shutdown(signum, frame):
    """Handle SIGTERM gracefully"""
    print(json.dumps({
        "type": "interrupted",
        "signal": signum,
        "timestamp": time.time()
    }), flush=True)
    sys.exit(128 + signum)

signal.signal(signal.SIGTERM, handle_shutdown)
signal.signal(signal.SIGINT, handle_shutdown)
```

---

## 7. Testing Checklist

### AI Agent Compatibility Tests

```python
def test_json_output():
    """Test --format json works"""
    result = subprocess.run(
        ['mlflow', 'experiments', 'list', '--format', 'json'],
        capture_output=True,
        text=True
    )
    data = json.loads(result.stdout)  # Should not raise
    assert 'experiments' in data

def test_non_tty_behavior():
    """Test output adjusts for non-TTY"""
    result = subprocess.run(
        ['mlflow', 'experiments', 'list'],
        capture_output=True,
        text=True
    )
    # Should auto-detect piped output
    data = json.loads(result.stdout)  # Should be JSON

def test_no_prompts_in_ci():
    """Test no interactive prompts in CI"""
    result = subprocess.run(
        ['mlflow', 'experiments', 'delete', '--experiment-id', '1'],
        env={'CI': '1'},
        capture_output=True,
        text=True,
        timeout=5  # Should not hang
    )
    # Should auto-confirm, not block

def test_exit_codes():
    """Test semantic exit codes"""
    result = subprocess.run(
        ['mlflow', 'experiments', 'delete', '--experiment-id', '999'],
        capture_output=True
    )
    assert result.returncode == 4  # NOT_FOUND

def test_streaming_output():
    """Test NDJSON streaming"""
    process = subprocess.Popen(
        ['mlflow', 'run', '--format', 'json', 'my-project/'],
        stdout=subprocess.PIPE,
        text=True
    )

    events = []
    for line in process.stdout:
        event = json.loads(line)
        events.append(event)
        if event['type'] == 'complete':
            break

    assert events[0]['type'] == 'start'
    assert events[-1]['type'] == 'complete'
```

---

## 8. Common Pitfalls

### ❌ Buffered Output

```python
# Bad - buffered
for i in range(10):
    print(json.dumps({"step": i}))
    time.sleep(1)
```

Output appears all at once after 10 seconds.

**Fix:**

```python
# Good - immediate
for i in range(10):
    print(json.dumps({"step": i}), flush=True)
    time.sleep(1)
```

---

### ❌ Inconsistent JSON Schema

```python
# Bad - different schemas
{"experiments": [...]}  # Version 1
{"data": [...]}         # Version 2 (breaks clients!)
```

**Fix:**

```python
# Good - versioned and stable
{
    "schema_version": "1.0",
    "experiments": [...]
}

{
    "schema_version": "2.0",
    "data": {...},
    "experiments": [...]  # Still present for backward compat
}
```

---

### ❌ Human-Only Error Messages

```python
# Bad
print("Error: Something went wrong!", file=sys.stderr)
```

**Fix:**

```python
# Good
print(json.dumps({
    "error": "Network timeout connecting to tracking server",
    "error_type": "NetworkError",
    "retryable": true,
    "details": {"endpoint": "http://localhost:5000", "timeout": 30}
}), file=sys.stderr)
```

---

### ❌ Blocking on Stdin

```python
# Bad - blocks if stdin is piped
user_input = input("Enter value: ")
```

**Fix:**

```python
# Good - detect TTY
if sys.stdin.isatty():
    user_input = input("Enter value: ")
else:
    user_input = os.getenv('DEFAULT_VALUE', 'default')
```

---

## 9. Real-World Examples

### Example 1: List Experiments

**Human (TTY):**

```bash
$ mlflow experiments list

Name              Experiment ID  Lifecycle Stage
my-experiment     1              active
test-experiment   2              active
```

**AI Agent (Non-TTY):**

```bash
$ mlflow experiments list
{"schema_version": "1.0", "experiments": [{"experiment_id": "1", "name": "my-experiment", "lifecycle_stage": "active"}, {"experiment_id": "2", "name": "test-experiment", "lifecycle_stage": "active"}]}
```

**With Explicit Flag:**

```bash
$ mlflow experiments list --format json
{
  "schema_version": "1.0",
  "experiments": [
    {"experiment_id": "1", "name": "my-experiment", "lifecycle_stage": "active"}
  ]
}
```

---

### Example 2: Training with Progress

**Human (TTY with progress bar):**

```bash
$ mlflow run my-project/
Starting run abc123...
Training: [████████████--------] 60% | Epoch 6/10 | Loss: 0.32
```

**AI Agent (NDJSON stream):**

```bash
$ mlflow run --format json my-project/
{"type": "start", "run_id": "abc123", "timestamp": 1635789000}
{"type": "metric", "key": "loss", "value": 0.52, "step": 1, "timestamp": 1635789001}
{"type": "metric", "key": "loss", "value": 0.41, "step": 2, "timestamp": 1635789002}
{"type": "complete", "run_id": "abc123", "status": "FINISHED"}
```

---

### Example 3: Delete with Confirmation

**Human (TTY with prompt):**

```bash
$ mlflow experiments delete --experiment-id 1
Delete experiment 'my-experiment' (42 runs)? (y/N): y
Experiment deleted successfully.
```

**AI Agent (auto-confirm):**

```bash
$ mlflow experiments delete --experiment-id 1 --yes --format json
{"status": "deleted", "experiment_id": "1", "runs_deleted": 42}
```

**Or with env var:**

```bash
$ export MLFLOW_ASSUME_YES=1
$ mlflow experiments delete --experiment-id 1 --format json
{"status": "deleted", "experiment_id": "1", "runs_deleted": 42}
```

---

## 10. Decision Tree

### Should I Use NDJSON Streaming?

```
Is the operation long-running (>5 seconds)?
├─ Yes
│  └─ Does it produce incremental results (metrics, logs, progress)?
│     ├─ Yes → Use NDJSON streaming ✅
│     └─ No → Use periodic status updates (text or JSON)
└─ No
   └─ Is it a query/list operation?
      ├─ Yes → Use structured JSON ✅
      └─ No → Use appropriate format (JSON for mutations)
```

### Should I Show a Progress Bar?

```
Is stdout a TTY?
├─ Yes (human user)
│  └─ Show progress bar (but provide --no-progress flag)
└─ No (AI agent or piped)
   └─ Stream NDJSON events or emit periodic status lines
```

### Should I Prompt for Confirmation?

```
Is stdin a TTY AND not CI environment?
├─ Yes → Show prompt (but provide --yes flag)
└─ No → Auto-confirm (agent-friendly)
```

---

## 11. Quick Wins

### Minimum Viable AI Agent Support

1. **Add `--format json` to one command** (2 hours)
   - Test with `jq`: `mlflow experiments list --format json | jq`

2. **Implement TTY detection** (1 hour)
   - Auto-disable color/prompts when piped

3. **Use semantic exit codes** (1 hour)
   - Return 0 for success, 1-10 for different error types

4. **Respect `NO_COLOR`** (30 minutes)
   - Check `os.getenv('NO_COLOR')` before using ANSI codes

5. **Add `--yes` flag to destructive operations** (1 hour)
   - Skip confirmation prompts

**Total: 5.5 hours for basic AI agent compatibility!**

---

## 12. Resources

### Standards

- **NO_COLOR:** https://no-color.org/
- **JSON Schema:** https://json-schema.org/
- **Semantic Versioning:** https://semver.org/

### Articles

- "Keep the Terminal Relevant: Patterns for AI Agent Driven CLIs" (InfoQ)
  - https://www.infoq.com/articles/ai-agent-cli/

### Reference Implementations

- **GitHub CLI (`gh`):** JSON output with field selection
- **kubectl:** Watch mode and JSON output
- **cargo/nextest:** Progress reporting

### Testing Tools

- **jq:** JSON parsing and filtering
  - `mlflow experiments list --format json | jq '.experiments[].name'`

- **pytest:** Testing CLI in Python
  ```python
  import subprocess
  result = subprocess.run(['mlflow', 'experiments', 'list', '--format', 'json'])
  ```

---

## Summary Card

| Pattern             | Use Case        | Priority | Effort         |
| ------------------- | --------------- | -------- | -------------- |
| `--format json`     | All queries     | P1       | 2h per command |
| NDJSON streaming    | Long operations | P1       | 4-6h           |
| Semantic exit codes | All commands    | P1       | 2h             |
| TTY detection       | All output      | P1       | 1h             |
| `--yes` flag        | Destructive ops | P1       | 1h             |
| `NO_COLOR` support  | All output      | P2       | 30m            |
| `--no-progress`     | Long operations | P2       | 1h             |
| Schema versioning   | JSON output     | P2       | 2h             |
| Structured errors   | All errors      | P2       | 2h             |
| Field selection     | Queries         | P3       | 4h             |

**Minimum viable AI agent support: ~8 hours**

**Full AI agent optimization: ~20 hours**

---

**Document Version:** 1.0
**Last Updated:** 2025-10-25
