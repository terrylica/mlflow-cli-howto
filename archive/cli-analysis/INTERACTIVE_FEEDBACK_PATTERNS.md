# Interactive Feedback Mechanisms for AI-Agent-Friendly CLI Tools

**Research Date:** 2025-10-25
**Version:** 1.0
**Research Context:** MLflow CLI design for AI agents

---

## Executive Summary

This document catalogs interactive feedback patterns in modern CLI tools and rates their suitability for AI agents. Based on empirical testing and industry research, **streaming newline-delimited JSON (NDJSON)** emerges as the optimal pattern for AI agents, while traditional progress bars and interactive prompts are actively harmful.

**Key Finding:** CLI tools must treat output formats as versioned API contracts, with machine-readable modes as first-class citizens, not afterthoughts.

---

## Research Methodology

### Tools Analyzed

1. **cargo/cargo-nextest** - Rust build system with sophisticated progress reporting
2. **gh (GitHub CLI)** - Native JSON output with watch modes
3. **docker** - Container management with streaming logs
4. **kubectl** - Kubernetes CLI with watch and JSON modes
5. **wandb** - ML experiment tracking with real-time streaming
6. **uv** - Python package manager with progress indicators

### Testing Approach

- Created working directory: `/tmp/mlflow-cli-ai-agent-research`
- Empirical testing of actual tools (cargo, gh CLI)
- Web research on AI agent CLI patterns (InfoQ article, OpenAI docs)
- Custom streaming pattern demonstrations (Python test script)

### Key Resources

- **Primary:** "Keep the Terminal Relevant: Patterns for AI Agent Driven CLIs" (InfoQ)
- **Secondary:** OpenAI Agents SDK streaming docs, Kubernetes kubectl issues, wandb documentation

---

## Pattern Catalog with AI Agent Suitability Ratings

### Rating System

- **AI-OPTIMAL** (★★★★★): Ideal for AI agents, should be default or easily accessible
- **AI-FRIENDLY** (★★★★☆): Works well with agents, minor parsing required
- **AI-NEUTRAL** (★★★☆☆): Usable but requires significant parsing or has limitations
- **AI-PROBLEMATIC** (★★☆☆☆): Causes issues for agents, needs escape hatches
- **AI-HOSTILE** (★☆☆☆☆): Breaks agent workflows, must be disabled

---

## 1. Streaming Output Patterns

### 1.1 Newline-Delimited JSON (NDJSON) ★★★★★ AI-OPTIMAL

**Description:** Stream one JSON object per line, immediately flushed.

**Example:**

```json
{"type": "start", "total_steps": 5}
{"type": "progress", "step": 1, "status": "running", "metrics": {"value": 0}}
{"type": "progress", "step": 2, "status": "running", "metrics": {"value": 10}}
{"type": "complete", "final_result": "success"}
```

**Real-world Examples:**

- GitHub Actions logs
- Docker container logs (with `--format json`)
- Kubernetes event streams

**AI Agent Benefits:**

- Line-by-line parsing with simple `json.loads()` per line
- No need to wait for entire response
- Can detect failures early and abort
- Naturally supports incremental processing
- Easy to grep/filter specific event types

**Implementation Pattern:**

```python
import json
import sys

def stream_progress(total_steps):
    print(json.dumps({"type": "start", "total_steps": total_steps}))
    sys.stdout.flush()

    for step in range(total_steps):
        event = {
            "type": "progress",
            "step": step + 1,
            "status": "running",
            "metrics": {"loss": 0.5 / (step + 1)}
        }
        print(json.dumps(event))
        sys.stdout.flush()

    print(json.dumps({"type": "complete", "status": "success"}))
    sys.stdout.flush()
```

**Best Practices:**

- Include `type` field to distinguish event categories
- Add `timestamp` for observability
- Use consistent schema across all events
- Version the schema: `{"schema_version": "1.0", ...}`
- Document schema with JSON Schema

**Trade-offs:**

- Slightly more verbose than plain text for humans
- Requires parsing in shell scripts (but `jq` handles this)

---

### 1.2 Structured JSON Output ★★★★☆ AI-FRIENDLY

**Description:** Complete JSON document at end of operation.

**Example (gh CLI):**

```bash
gh run list --json status,conclusion,name,createdAt --limit 5
```

Output:

```json
[
  {
    "status": "completed",
    "conclusion": "success",
    "name": "CI",
    "createdAt": "2025-10-25T05:01:21Z"
  },
  {
    "status": "completed",
    "conclusion": "success",
    "name": "Build",
    "createdAt": "2025-10-25T05:00:40Z"
  }
]
```

**Real-world Examples:**

- `gh` (GitHub CLI): `--json` flag with 21+ field options
- `docker inspect`: Full JSON container metadata
- `kubectl get -o json`: Complete resource definitions

**AI Agent Benefits:**

- Well-defined schema
- Easy parsing with standard libraries
- No ambiguity in data structure
- Can be versioned and validated

**Limitations for AI Agents:**

- Must wait for entire operation to complete
- No progress updates during long operations
- Cannot detect failures until end
- Buffering can hide issues

**Best Practices:**

- Provide `--json` flag on all commands
- Support field selection: `--json field1,field2,field3`
- Version output schema
- Validate with JSON Schema in CI/CD

---

### 1.3 Line-by-Line Text Streaming ★★★☆☆ AI-NEUTRAL

**Description:** Plain text output, one line per event/update.

**Example (cargo build):**

```
   Compiling test_project v0.1.0 (/tmp/test-cargo-project)
    Finished `dev` profile [optimized + debuginfo] target(s) in 0.73s
```

**Example (cargo nextest):**

```
────────────
 Nextest run ID 67378046-b2f6-4c51-9c3f-a47c1085ad4e with nextest profile: default
    Starting 3 tests across 2 binaries
        PASS [   0.005s] test_project::test_example tests::test_fast
        PASS [   0.210s] test_project::test_example tests::test_medium
        PASS [   0.511s] test_project::test_example tests::test_slow
────────────
     Summary [   0.511s] 3 tests run: 3 passed, 0 skipped
```

**AI Agent Benefits:**

- Can parse incrementally
- Regular patterns enable regex extraction
- Familiar to most tools

**Limitations for AI Agents:**

- Requires pattern matching and regex
- Formatting changes break parsers
- Ambiguous structure (is separator important?)
- Color codes interfere (need `--no-color`)
- Column alignment wastes tokens

**When to Use:**

- Human-readable primary output
- Provide `--format json` alternative
- Ensure consistent structure across versions

**Escape Hatches Required:**

- `--no-color` / `NO_COLOR=1` environment variable
- `--format json` for machine parsing
- Stable line formats (semantic versioning)

---

### 1.4 Table Output ★★☆☆☆ AI-PROBLEMATIC

**Description:** Columnar ASCII tables with alignment.

**Example (gh run list):**

```
completed	success	release: 0.71.1	CI	release-please--branches--main--changes--next	pull_request	18798495226	47s	2025-10-25T05:01:21Z
completed	skipped	release: 0.71.1	CI	release-please--branches--main--changes--next	pull_request	18798495221	1s	2025-10-25T05:01:21Z
```

**AI Agent Problems:**

- Requires splitting on tabs/whitespace
- Column alignment can break with long values
- Headers may be separated or inconsistent
- Difficult to distinguish data from formatting
- Tokens wasted on whitespace

**Better Alternative:**

```bash
gh run list --json status,conclusion,displayTitle,name
```

**When Acceptable:**

- Short-lived tools for human inspection only
- Provide `--format=json` or `--format=tsv` flag
- Use TSV (tab-separated) over space-aligned tables

**Escape Hatches:**

- `--format json` (preferred)
- `--format tsv` (parseable but fragile)
- `--no-header` to skip header row

---

## 2. Progress Indicators

### 2.1 Progress Bars (ANSI Animation) ★☆☆☆☆ AI-HOSTILE

**Description:** Animated bars using carriage returns (`\r`) to overwrite same line.

**Example:**

```
[████████████████------------------------------------] 35%
```

**Real-world Examples:**

- `curl` downloads: `[=>                    ] 12%`
- `npm install`: `⸩ ⠋ idealTree:...`
- Python `tqdm`: `76%|████████   | 760/1000 [00:12<00:03, 62.33it/s]`

**AI Agent Problems:**

- Only shows final state when buffered
- Overwriting same line loses history
- Cannot parse intermediate progress
- ANSI escape codes add noise
- Causes timeout confusion (no output for seconds)

**Human Benefits:**

- Visually appealing
- Shows percentage and ETA clearly
- Familiar UX

**Solution:**

- Disable with `--no-progress` flag
- Alternative: stream JSON events instead
- Environment variable: `TOOL_NO_PROGRESS=1`

**Example Alternative (NDJSON):**

```json
{"type": "progress", "percent": 35, "items_completed": 35, "items_total": 100}
{"type": "progress", "percent": 72, "items_completed": 72, "items_total": 100}
{"type": "complete", "items_completed": 100, "duration_seconds": 5.2}
```

---

### 2.2 Spinner Animations ★☆☆☆☆ AI-HOSTILE

**Description:** Rotating characters to indicate activity.

**Examples:**

- `⠋ ⠙ ⠹ ⠸ ⠼ ⠴ ⠦ ⠧ ⠇ ⠏`
- `|  /  -  \`

**AI Agent Problems:**

- Pure visual feedback, no semantic content
- Overwrites same line repeatedly
- Provides zero information beyond "still running"
- Can hide actual errors behind animation

**Better Alternative:**

- Emit timestamped events: `{"type": "heartbeat", "timestamp": 1635789012}`
- Or simply: new line every N seconds with status

**When Acceptable:**

- Never as sole output mechanism
- OK if combined with periodic status lines
- Must have `--no-spinner` escape hatch

---

### 2.3 Periodic Status Updates ★★★★☆ AI-FRIENDLY

**Description:** Print status lines at regular intervals without overwriting.

**Example:**

```
[2025-10-25 10:00:01] Starting training...
[2025-10-25 10:00:05] Epoch 1/10 - Loss: 0.52
[2025-10-25 10:00:09] Epoch 2/10 - Loss: 0.41
[2025-10-25 10:00:13] Epoch 3/10 - Loss: 0.35
```

**AI Agent Benefits:**

- Each line contains full state
- No overwrites - all history preserved
- Easy to parse with timestamps
- Can detect hangs (no output = problem)

**Best Practices:**

- Use ISO 8601 timestamps
- Include operation context in each line
- For AI agents: prefer NDJSON format
- Keep interval reasonable (not every millisecond)

**NDJSON Version:**

```json
{"timestamp": "2025-10-25T10:00:01Z", "type": "status", "message": "Starting training"}
{"timestamp": "2025-10-25T10:00:05Z", "type": "epoch", "epoch": 1, "total_epochs": 10, "loss": 0.52}
{"timestamp": "2025-10-25T10:00:09Z", "type": "epoch", "epoch": 2, "total_epochs": 10, "loss": 0.41}
```

---

## 3. Interactive Prompts

### 3.1 Confirmation Prompts ★☆☆☆☆ AI-HOSTILE

**Description:** Wait for user input before proceeding.

**Example:**

```
Are you sure you want to delete 'production-db'? (y/N):
```

**AI Agent Problems:**

- Blocks indefinitely waiting for stdin
- Agents cannot interact with prompts
- Pipeline hangs silently
- No programmatic override

**Critical Issue from InfoQ Article:**

> "AI agents cannot interact with prompts or navigate pagers. Agents chain commands together in quick sequences where one command's output is piped to another command's input."

**Required Escape Hatches:**

1. **Flags:** `--yes`, `--force`, `--no-prompt`, `--non-interactive`
2. **Environment Variable:** `TOOL_ASSUME_YES=1`, `CI=true`
3. **Stdin Detection:** Auto-disable prompts if stdin is not a TTY

**Example Implementation:**

```python
import sys

def confirm_action(message, force=False):
    if force or not sys.stdin.isatty() or os.getenv('CI'):
        return True  # Auto-confirm in non-interactive mode

    response = input(f"{message} (y/N): ")
    return response.lower() == 'y'
```

**Best Practice:**

```bash
# Good: Provide override
mlflow server start --yes

# Good: Environment variable
export MLFLOW_ASSUME_YES=1
mlflow server start

# Good: Auto-detect
if ! [ -t 0 ]; then
    # stdin is not a terminal, disable prompts
fi
```

---

### 3.2 Interactive Selection Menus ★☆☆☆☆ AI-HOSTILE

**Description:** Arrow key navigation, multi-select, etc.

**Example:**

```
? Select model to deploy:
  ❯ model-v1.0.0
    model-v2.0.0
    model-v3.0.0
```

**AI Agent Problems:**

- Requires terminal control sequences
- Cannot be scripted
- No stdin/stdout processing

**Solution:**

- Accept selection via flag: `--model=model-v1.0.0`
- Accept index: `--model-index=0`
- Accept JSON config: `--config=selection.json`

**Never use interactive menus as the only interface.**

---

## 4. Watch Mode and Continuous Monitoring

### 4.1 Watch Mode with --watch Flag ★★★☆☆ AI-NEUTRAL

**Description:** Continuously poll and update display.

**Example (kubectl):**

```bash
kubectl get pods --watch
```

**Behavior:**

- Prints initial state
- Streams updates as they occur
- Continues until interrupted

**AI Agent Considerations:**

**Works Well:**

- Streaming updates are parseable line-by-line
- Can pipe to monitoring script
- Exit on specific condition

**Problematic:**

- May clear screen or overwrite lines
- No clear "done" signal
- Must handle SIGTERM gracefully

**Best Practice for AI Agents:**

- Prefer timeout: `kubectl get pods --watch --timeout=30s`
- Or event-based: wait for specific condition, then exit
- Stream NDJSON instead of table updates

**Known Issues:**

- kubectl `--watch` with `--output=json` has bugs (GitHub issue #542)
- May not stream updates in JSON mode

**Recommendation:**

- For AI agents: poll with `--output=json` instead of `--watch`
- Or use event streams (Kubernetes watch API)

---

### 4.2 Follow Mode (Logs) ★★★★☆ AI-FRIENDLY

**Description:** Stream logs continuously (like `tail -f`).

**Example:**

```bash
kubectl logs pod-name --follow
docker logs container-id --follow
```

**AI Agent Benefits:**

- Clear line-by-line output
- Can grep/filter in real-time
- Easy to parse
- Exit cleanly on container stop

**Best Practices:**

- Add `--timestamps` for observability
- Support `--since=5m` to avoid overwhelming output
- Provide `--tail=100` to limit initial lines

**NDJSON Enhancement:**

```bash
docker logs container-id --follow --format json
```

Output:

```json
{"log": "Starting server...\n", "stream": "stdout", "time": "2025-10-25T10:00:00.000Z"}
{"log": "Server listening on port 8080\n", "stream": "stdout", "time": "2025-10-25T10:00:01.000Z"}
```

---

## 5. Real-time Metrics and Live Updates

### 5.1 Live Metrics Dashboard (TUI) ★☆☆☆☆ AI-HOSTILE

**Description:** Full-screen terminal UI with live updates.

**Examples:**

- `k9s` (Kubernetes dashboard)
- `htop` (process monitor)
- `wandb` interactive dashboard

**AI Agent Problems:**

- Requires terminal control
- Cannot parse ncurses output
- No structured data export

**Solution:**

- Provide `--format json` alternative
- Or separate commands: `tool metrics --json` vs `tool dashboard`

---

### 5.2 Streaming Metrics (NDJSON) ★★★★★ AI-OPTIMAL

**Description:** Stream metrics as NDJSON events.

**Example (MLflow-style):**

```json
{"type": "metric", "key": "train_loss", "value": 0.52, "step": 1, "timestamp": 1635789001}
{"type": "metric", "key": "train_accuracy", "value": 0.73, "step": 1, "timestamp": 1635789001}
{"type": "metric", "key": "train_loss", "value": 0.41, "step": 2, "timestamp": 1635789002}
{"type": "metric", "key": "train_accuracy", "value": 0.81, "step": 2, "timestamp": 1635789002}
```

**AI Agent Benefits:**

- Real-time parsing
- Can aggregate/filter metrics programmatically
- Detect anomalies early
- Build live dashboards or alerts

**Implementation:**

```python
import json
import time

def log_metric_stream(key, value, step):
    event = {
        "type": "metric",
        "key": key,
        "value": value,
        "step": step,
        "timestamp": int(time.time())
    }
    print(json.dumps(event), flush=True)

# Usage in training loop
for step in range(num_steps):
    loss = train_step()
    log_metric_stream("train_loss", loss, step)
```

**Best Practices:**

- Include `timestamp` for time-series analysis
- Use `step` for ordered metrics (epochs, batches)
- Group related metrics with same timestamp/step
- Document metric schema

---

## 6. Error Handling and Exit Codes

### 6.1 Semantic Exit Codes ★★★★★ AI-OPTIMAL

**Description:** Use exit codes to indicate success/failure type.

**Standard (from InfoQ article):**

- `0` - Success
- `1-2` - Correctable errors (retry possible)
- `3-125` - Application-specific failures
- `126` - Command cannot execute
- `127` - Command not found
- `128+N` - Terminated by signal N

**AI Agent Benefits:**

- Immediate success/failure detection
- Can decide retry strategy based on code
- No need to parse error messages

**Best Practice:**

```python
import sys

EXIT_SUCCESS = 0
EXIT_VALIDATION_ERROR = 1  # Retry with different input
EXIT_NETWORK_ERROR = 2     # Retry with backoff
EXIT_CONFIG_ERROR = 3      # Don't retry, fix config
EXIT_AUTH_ERROR = 4        # Don't retry, need credentials

def main():
    try:
        result = do_work()
        sys.exit(EXIT_SUCCESS)
    except ValidationError:
        print(json.dumps({"error": "Invalid input", "type": "validation"}))
        sys.exit(EXIT_VALIDATION_ERROR)
    except NetworkError:
        print(json.dumps({"error": "Network timeout", "type": "network", "retryable": True}))
        sys.exit(EXIT_NETWORK_ERROR)
```

**Document Exit Codes:**

- In `--help` output
- In API documentation
- As constants in code

---

### 6.2 Structured Error Output ★★★★★ AI-OPTIMAL

**Description:** Error messages in JSON format.

**Example:**

```json
{
  "error": "Authentication failed",
  "error_type": "AuthenticationError",
  "retryable": false,
  "details": {
    "endpoint": "https://api.example.com/login",
    "status_code": 401
  },
  "suggestion": "Run 'mlflow auth login' to authenticate"
}
```

**AI Agent Benefits:**

- Can parse error programmatically
- Extract actionable information
- Determine retry strategy
- Generate helpful responses to users

**Best Practice:**

```python
def print_error(error_type, message, retryable=False, details=None):
    error_obj = {
        "error": message,
        "error_type": error_type,
        "retryable": retryable,
        "timestamp": int(time.time())
    }
    if details:
        error_obj["details"] = details

    print(json.dumps(error_obj), file=sys.stderr, flush=True)
```

---

## 7. Async Operations and Background Jobs

### 7.1 Fire-and-Forget ★★☆☆☆ AI-PROBLEMATIC

**Description:** Start operation, return immediately with job ID.

**Example:**

```bash
$ mlflow server start --background
Server started with PID 12345
```

**AI Agent Problems:**

- No way to know when job completes
- Must poll separately
- Error detection delayed

**Better Pattern:**

```bash
$ mlflow server start --background --format json
{"status": "started", "pid": 12345, "port": 5000, "log_file": "/tmp/mlflow-12345.log"}
```

**Best Practice:**

- Return JSON with job metadata
- Provide status check command: `mlflow server status --pid 12345 --json`
- Provide wait command: `mlflow server wait --pid 12345 --timeout 30s`

---

### 7.2 Async with Progress Streaming ★★★★★ AI-OPTIMAL

**Description:** Start job, stream progress via NDJSON, exit when complete.

**Example:**

```bash
$ mlflow train --config config.yaml --format json
{"type": "start", "job_id": "abc123", "status": "initializing"}
{"type": "progress", "job_id": "abc123", "epoch": 1, "loss": 0.52}
{"type": "progress", "job_id": "abc123", "epoch": 2, "loss": 0.41}
{"type": "complete", "job_id": "abc123", "status": "success", "model_path": "runs/abc123/model"}
```

**AI Agent Benefits:**

- Single command, no polling needed
- Real-time progress updates
- Clear completion signal
- Structured output for all events

**Implementation Pattern:**

```python
def run_training_with_streaming(config):
    job_id = generate_job_id()

    print(json.dumps({"type": "start", "job_id": job_id, "status": "initializing"}))

    for epoch in range(num_epochs):
        loss = train_epoch()
        print(json.dumps({
            "type": "progress",
            "job_id": job_id,
            "epoch": epoch + 1,
            "loss": loss,
            "timestamp": time.time()
        }))

    model_path = save_model()
    print(json.dumps({
        "type": "complete",
        "job_id": job_id,
        "status": "success",
        "model_path": model_path
    }))
```

---

## Design Recommendations for MLflow CLI

### For AI Agents (Priority 1)

1. **Default to NDJSON streaming for long operations**
   - `mlflow train` → stream epoch metrics as NDJSON
   - `mlflow server start` → stream startup events

2. **Provide `--format json` on ALL commands**
   - `mlflow models list --format json`
   - `mlflow experiments search --format json`

3. **Disable interactive features by default in non-TTY**

   ```python
   if not sys.stdin.isatty() or os.getenv('CI'):
       disable_prompts = True
       disable_progress_bars = True
   ```

4. **Use semantic exit codes**
   - Document all exit codes
   - Make retryable vs non-retryable errors distinct

5. **Provide escape hatches for human conveniences**
   - `--no-progress` to disable progress bars
   - `--yes` to skip confirmations
   - `--no-color` or respect `NO_COLOR` env var

6. **Version output schemas**

   ```json
   { "schema_version": "1.0", "type": "metric", "key": "loss", "value": 0.5 }
   ```

7. **Stream to stdout, errors to stderr**
   - Structured events → stdout
   - Error messages → stderr
   - Both in JSON format

---

### For Humans (Priority 2)

1. **Provide rich table output by default in TTY**

   ```
   mlflow experiments list  # Pretty table if TTY
   mlflow experiments list --format json  # JSON for piping
   ```

2. **Progress bars are OK in TTY mode**
   - But must disable when stdout is piped
   - Or provide `--no-progress` flag

3. **Color output in TTY**
   - Auto-disable if `NO_COLOR` env var set
   - Auto-disable if output is not TTY

4. **Interactive prompts are OK with escape hatches**
   - Always provide `--yes` flag
   - Auto-disable in CI environments

---

## Key Insights from InfoQ Article

**Quote 1: Output as API Contract**

> "Treat structured outputs (JSON/YAML/TOML) as versioned APIs. Add explicit schemas using JSON Schema or CUE. Validate schemas in CI/CD pipelines before release. Require major version bumps for breaking changes."

**Implication:** MLflow CLI JSON output should be:

- Documented with JSON Schema
- Validated in tests
- Versioned (breaking changes = major version bump)

---

**Quote 2: No Interactive Features for Agents**

> "AI agents cannot interact with prompts or navigate pagers. Three escape routes: explicit flags (`--no-prompt`), environment variables (`MYCLI_NO_COLOR=true`), and semantic exit codes."

**Implication:** Every interactive feature needs a programmatic override:

- Prompts → `--yes` flag
- Pagers → `--no-pager` flag
- Progress bars → `--no-progress` flag

---

**Quote 3: Tokens are Currency**

> "Tokens are currency for AI agents, so faster feedback enables better token utilization. Provide early validation, dry-run modes, and progress reporting for long-running tasks."

**Implication:**

- Validate inputs immediately (fail fast)
- Provide `--dry-run` or `--check` mode
- Stream progress, don't make agents wait blindly

---

**Quote 4: Human vs Agent Asymmetry**

> "Human users can adapt to CLI changes; automated systems fail catastrophically. This asymmetry demands higher standards for CLI stability and backward compatibility."

**Implication:**

- Never break JSON output format without major version bump
- Deprecate features with warnings + migration path
- Test backward compatibility in CI

---

## Comparison Matrix

| Pattern                    | Human UX | AI Agent UX | Streaming | Parseable | Recommended              |
| -------------------------- | -------- | ----------- | --------- | --------- | ------------------------ |
| NDJSON                     | ★★★☆☆    | ★★★★★       | ✅        | ✅        | ✅ Default for agents    |
| Structured JSON            | ★★★☆☆    | ★★★★☆       | ❌        | ✅        | ✅ For queries           |
| Text streaming             | ★★★★☆    | ★★★☆☆       | ✅        | ⚠️        | ⚠️ With --no-color       |
| Table output               | ★★★★★    | ★★☆☆☆       | ❌        | ⚠️        | ⚠️ TTY only              |
| Progress bars              | ★★★★★    | ★☆☆☆☆       | ✅        | ❌        | ❌ Disable for agents    |
| Spinners                   | ★★★☆☆    | ★☆☆☆☆       | ✅        | ❌        | ❌ Disable for agents    |
| Periodic status            | ★★★★☆    | ★★★★☆       | ✅        | ✅        | ✅ With timestamps       |
| Confirmation prompts       | ★★★★★    | ★☆☆☆☆       | ❌        | ❌        | ❌ Need --yes flag       |
| Interactive menus          | ★★★★★    | ★☆☆☆☆       | ❌        | ❌        | ❌ Need flag alternative |
| Watch mode (table)         | ★★★★☆    | ★★☆☆☆       | ✅        | ⚠️        | ⚠️ Limited               |
| Follow logs (plain)        | ★★★★☆    | ★★★★☆       | ✅        | ✅        | ✅ With --timestamps     |
| Follow logs (JSON)         | ★★★☆☆    | ★★★★★       | ✅        | ✅        | ✅ Ideal                 |
| TUI Dashboard              | ★★★★★    | ★☆☆☆☆       | ✅        | ❌        | ❌ Separate from CLI     |
| Streaming metrics (NDJSON) | ★★★☆☆    | ★★★★★       | ✅        | ✅        | ✅ ML workflows          |
| Semantic exit codes        | ★★★☆☆    | ★★★★★       | N/A       | ✅        | ✅ Essential             |
| Structured errors (JSON)   | ★★★☆☆    | ★★★★★       | N/A       | ✅        | ✅ Essential             |

**Legend:**

- ✅ = Yes/Good
- ❌ = No/Bad
- ⚠️ = Conditional/Limited
- ★ = Rating (1-5)

---

## Testing Checklist for MLflow CLI

### AI Agent Compatibility Testing

- [ ] All commands support `--format json` or equivalent
- [ ] JSON output has documented schema (JSON Schema file)
- [ ] JSON output is validated in CI tests
- [ ] Breaking changes to JSON output trigger major version bump
- [ ] All long-running operations stream progress (NDJSON or periodic status)
- [ ] All commands work with stdin/stdout/stderr piping
- [ ] No commands hang waiting for interactive input in non-TTY
- [ ] Exit codes are semantic and documented
- [ ] Errors are emitted as structured JSON to stderr
- [ ] `NO_COLOR` environment variable is respected
- [ ] `--no-progress` flag disables progress bars
- [ ] `--yes` flag skips all confirmation prompts
- [ ] Commands detect `CI=true` and disable interactive features
- [ ] Commands detect non-TTY stdout and adjust output format
- [ ] Schema versioning is included in JSON output
- [ ] Streaming output uses `flush=True` for immediate visibility

### Human UX Testing

- [ ] Pretty tables in TTY mode
- [ ] Color output in TTY mode (but respects `NO_COLOR`)
- [ ] Progress bars show percentage and ETA
- [ ] Error messages are helpful and actionable
- [ ] `--help` is comprehensive and includes examples
- [ ] Confirmation prompts prevent accidental destructive actions
- [ ] Long operations show periodic status updates

---

## Conclusion

**For AI agents, the optimal pattern is:**

1. **NDJSON streaming** for long-running operations (training, serving)
2. **Structured JSON** for queries and status checks
3. **Semantic exit codes** for all commands
4. **Escape hatches** for all interactive features (`--yes`, `--no-progress`, `--no-color`)
5. **TTY detection** to auto-adjust output format
6. **Schema versioning** for all JSON output
7. **Stderr for errors** in JSON format

**This approach provides:**

- Real-time feedback without token waste
- Structured, parseable output
- Backward compatibility through versioning
- Dual UX for humans and agents

**Critical principle:** Treat CLI output as a versioned API contract, not ephemeral text.

---

## References

1. "Keep the Terminal Relevant: Patterns for AI Agent Driven CLIs" - InfoQ (2024)
   - https://www.infoq.com/articles/ai-agent-cli/

2. GitHub CLI (`gh`) - JSON output patterns
   - https://cli.github.com/manual/gh_run_list

3. Kubernetes kubectl - Watch mode and JSON output
   - https://github.com/kubernetes/kubectl/issues/542

4. OpenAI Agents SDK - Streaming documentation
   - https://openai.github.io/openai-agents-python/streaming/

5. Weights & Biases (wandb) - Real-time metrics tracking
   - https://docs.wandb.ai/guides/track/log/

6. Cargo nextest - Test progress reporting
   - https://nexte.st/

---

## Appendix: Code Examples

### A1. NDJSON Streaming Implementation

```python
#!/usr/bin/env python3
"""NDJSON streaming example for MLflow-style training"""

import json
import sys
import time

def stream_event(event_type, **kwargs):
    """Emit a single NDJSON event"""
    event = {"type": event_type, "timestamp": time.time(), **kwargs}
    print(json.dumps(event), flush=True)

def train_model(config):
    """Simulate model training with NDJSON progress streaming"""

    # Start event
    stream_event("start", config=config, total_epochs=10)

    # Training loop
    for epoch in range(1, 11):
        # Simulate training
        time.sleep(0.5)
        loss = 1.0 / epoch
        accuracy = min(0.95, 0.5 + (epoch * 0.05))

        # Emit progress
        stream_event(
            "epoch",
            epoch=epoch,
            total_epochs=10,
            metrics={"loss": loss, "accuracy": accuracy}
        )

    # Complete event
    model_path = f"/tmp/models/model-{int(time.time())}"
    stream_event(
        "complete",
        status="success",
        model_path=model_path,
        final_metrics={"loss": 0.1, "accuracy": 0.95}
    )

    return 0  # Exit code

if __name__ == "__main__":
    config = {"learning_rate": 0.001, "batch_size": 32}
    sys.exit(train_model(config))
```

**Output:**

```json
{"type": "start", "timestamp": 1635789000.123, "config": {"learning_rate": 0.001, "batch_size": 32}, "total_epochs": 10}
{"type": "epoch", "timestamp": 1635789000.623, "epoch": 1, "total_epochs": 10, "metrics": {"loss": 1.0, "accuracy": 0.55}}
{"type": "epoch", "timestamp": 1635789001.123, "epoch": 2, "total_epochs": 10, "metrics": {"loss": 0.5, "accuracy": 0.6}}
...
{"type": "complete", "timestamp": 1635789005.123, "status": "success", "model_path": "/tmp/models/model-1635789005", "final_metrics": {"loss": 0.1, "accuracy": 0.95}}
```

---

### A2. TTY Detection and Format Selection

```python
#!/usr/bin/env python3
"""Auto-detect output format based on environment"""

import sys
import os
import json

def should_use_json_output():
    """Determine if JSON output should be used"""
    # Explicit flag takes precedence
    if '--format=json' in sys.argv:
        return True

    # CI environment
    if os.getenv('CI'):
        return True

    # Stdout is not a terminal (piped/redirected)
    if not sys.stdout.isatty():
        return True

    # Default: use human-friendly output in TTY
    return False

def print_results(data):
    """Print results in appropriate format"""
    if should_use_json_output():
        # Machine-readable JSON
        print(json.dumps(data, indent=2))
    else:
        # Human-friendly table
        print(f"{'Name':<20} {'Status':<10} {'Created'}")
        print("-" * 50)
        for item in data:
            print(f"{item['name']:<20} {item['status']:<10} {item['created']}")

# Example usage
data = [
    {"name": "experiment-1", "status": "running", "created": "2025-10-25"},
    {"name": "experiment-2", "status": "complete", "created": "2025-10-24"},
]

print_results(data)
```

---

### A3. Semantic Exit Codes

```python
#!/usr/bin/env python3
"""Semantic exit codes for error handling"""

import sys

# Define exit codes
EXIT_SUCCESS = 0
EXIT_VALIDATION_ERROR = 1      # Bad input, retry with different args
EXIT_NETWORK_ERROR = 2         # Transient network issue, retry
EXIT_AUTH_ERROR = 3            # Need to authenticate, don't retry
EXIT_NOT_FOUND_ERROR = 4       # Resource not found, don't retry
EXIT_PERMISSION_ERROR = 5      # Permission denied, don't retry
EXIT_INTERNAL_ERROR = 10       # Internal bug, report issue

def validate_input(value):
    """Simulate input validation"""
    if not value:
        raise ValueError("Input cannot be empty")
    if not value.isdigit():
        raise ValueError("Input must be numeric")
    return int(value)

def main():
    try:
        # Attempt operation
        if len(sys.argv) < 2:
            print(json.dumps({
                "error": "Missing required argument",
                "type": "ValidationError",
                "retryable": True,
                "usage": "command <value>"
            }), file=sys.stderr)
            sys.exit(EXIT_VALIDATION_ERROR)

        value = validate_input(sys.argv[1])

        # Success
        print(json.dumps({"result": value * 2}))
        sys.exit(EXIT_SUCCESS)

    except ValueError as e:
        print(json.dumps({
            "error": str(e),
            "type": "ValidationError",
            "retryable": True
        }), file=sys.stderr)
        sys.exit(EXIT_VALIDATION_ERROR)

    except Exception as e:
        print(json.dumps({
            "error": "Internal error occurred",
            "type": "InternalError",
            "retryable": False,
            "details": str(e)
        }), file=sys.stderr)
        sys.exit(EXIT_INTERNAL_ERROR)

if __name__ == "__main__":
    main()
```

---

### A4. Progress Streaming with Backoff

```python
#!/usr/bin/env python3
"""Long-running operation with periodic progress updates"""

import json
import sys
import time

def long_operation(total_items, no_progress=False):
    """Simulate long operation with optional progress"""

    start_time = time.time()

    if not no_progress:
        print(json.dumps({
            "type": "start",
            "total_items": total_items,
            "timestamp": start_time
        }), flush=True)

    for i in range(total_items):
        # Simulate work
        time.sleep(0.1)

        # Emit progress (backoff: every 10 items or last item)
        if not no_progress and (i % 10 == 0 or i == total_items - 1):
            elapsed = time.time() - start_time
            rate = (i + 1) / elapsed if elapsed > 0 else 0
            eta = (total_items - i - 1) / rate if rate > 0 else 0

            print(json.dumps({
                "type": "progress",
                "items_completed": i + 1,
                "total_items": total_items,
                "percent": round((i + 1) / total_items * 100, 1),
                "elapsed_seconds": round(elapsed, 2),
                "eta_seconds": round(eta, 2),
                "rate_per_second": round(rate, 2)
            }), flush=True)

    if not no_progress:
        print(json.dumps({
            "type": "complete",
            "total_items": total_items,
            "duration_seconds": round(time.time() - start_time, 2)
        }), flush=True)

if __name__ == "__main__":
    no_progress = '--no-progress' in sys.argv
    long_operation(100, no_progress=no_progress)
```

---

## Document Metadata

- **Author:** Claude Code (AI Agent Research)
- **Date:** 2025-10-25
- **Version:** 1.0
- **Research Context:** MLflow CLI design for AI agent compatibility
- **Sources:** InfoQ article, GitHub CLI, kubectl, cargo, wandb, empirical testing
- **Target Audience:** MLflow maintainers, CLI tool developers, AI agent developers
