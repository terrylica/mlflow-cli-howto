# Quick Reference: Terminal-Enhanced MLflow CLI

**One-page cheat sheet for AI agents**

---

## Environment Capabilities (Verified)

```bash
Terminal: Ghostty 1.2.3 (TERM=xterm-ghostty)
Multiplexer: Zellij (50K scrollback, crash recovery)
Shell: zsh + Atuin history
Colors: 256 + truecolor (COLORTERM=truecolor)
```

✅ OSC 8 (hyperlinks) | ✅ OSC 52 (clipboard) | ✅ OSC 9 (notifications)
✅ ANSI colors | ✅ Unicode emoji | ✅ Session persistence

---

## Code Snippets (Copy-Paste Ready)

### 1. Clickable Hyperlink (OSC 8)

```python
def format_hyperlink(url, text=None):
    """Make terminal URL clickable"""
    text = text or url
    return f"\033]8;;{url}\033\\{text}\033]8;;\033\\"

# Usage
print(format_hyperlink("http://localhost:5000/#/experiments/1", "View Experiment"))
```

### 2. Copy to Clipboard (OSC 52)

```python
import base64

def copy_to_clipboard(text):
    """Copy text to clipboard (works over SSH)"""
    b64 = base64.b64encode(text.encode()).decode()
    print(f"\033]52;c;{b64}\a", end="", flush=True)

# Usage
copy_to_clipboard("run_id_abc123")
```

### 3. Colored Status with Emoji

```python
def format_status(status):
    """Format status with color and emoji"""
    colors = {"green": "\033[32m", "red": "\033[31m", "reset": "\033[0m"}
    emoji = {"ACTIVE": "🚀", "FAILED": "❌", "FINISHED": "✅"}

    color = colors["green"] if status == "ACTIVE" else colors["red"]
    icon = emoji.get(status, "")
    return f"{icon} {color}{status}{colors['reset']}"

# Usage
print(f"Status: {format_status('ACTIVE')}")
```

### 4. Progress Bar

```python
def show_progress(current, total):
    """Display Unicode progress bar"""
    filled = int(40 * current / total)
    bar = "▓" * filled + "░" * (40 - filled)
    percent = 100 * current / total
    print(f"\rProgress: [{bar}] {percent:.1f}% 🚀", end="", flush=True)
    if current >= total:
        print(" ✅")

# Usage
for i in range(1, 11):
    show_progress(i, 10)
    time.sleep(0.1)
```

### 5. Terminal Notification (OSC 9, Ghostty)

```python
def notify(message):
    """Send terminal notification"""
    print(f"\033]9;{message}\033\\", end="", flush=True)

# Usage
notify("Experiment completed ✅")
```

### 6. Window Title (OSC 0/2)

```python
def set_title(title):
    """Set terminal window title"""
    print(f"\033]0;{title}\007", end="", flush=True)

# Usage (check CLAUDE_CODE_DISABLE_TERMINAL_TITLE first)
if os.environ.get("CLAUDE_CODE_DISABLE_TERMINAL_TITLE") != "1":
    set_title("MLflow: experiment-name")
```

### 7. Working Directory Tracking (OSC 7)

```python
import socket, os

def update_working_directory():
    """Track working directory changes"""
    hostname = socket.gethostname()
    cwd = os.getcwd()
    print(f"\033]7;file://{hostname}{cwd}\033\\", end="", flush=True)

# Usage
update_working_directory()
```

---

## MLflow CLI Enhancement Examples

### Enhanced Experiment Creation

```python
def create_experiment_enhanced(name):
    import mlflow

    # Create experiment
    exp_id = mlflow.create_experiment(name)

    # Generate clickable URL
    url = f"http://localhost:5000/#/experiments/{exp_id}"
    link = format_hyperlink(url, "View in MLflow UI")

    # Output with enhancements
    print(f"✅ Experiment created: {exp_id}")
    print(f"🔗 {link}")

    # Copy ID to clipboard
    copy_to_clipboard(exp_id)
    print("📋 Experiment ID copied to clipboard")

    # Send notification
    notify(f"Experiment '{name}' created")

    return exp_id
```

### Enhanced Run Listing

```python
def list_runs_enhanced(experiment_id):
    import mlflow

    runs = mlflow.search_runs(experiment_id)

    print(f"\n{'Run ID':<40} {'Status':<20} {'Metrics'}")
    print("-" * 80)

    for _, run in runs.iterrows():
        run_id = run['run_id']
        status = format_status(run['status'])
        metrics = run.get('metrics.accuracy', 'N/A')

        # Make run ID clickable
        url = f"http://localhost:5000/#/experiments/{experiment_id}/runs/{run_id}"
        link = format_hyperlink(url, run_id[:8])

        print(f"{link:<40} {status:<30} {metrics}")
```

### Training with Progress

```python
def train_with_progress(epochs=10):
    import mlflow

    with mlflow.start_run():
        for epoch in range(1, epochs + 1):
            # Simulate training
            loss = 1.0 / epoch

            # Log metrics
            mlflow.log_metric("loss", loss, step=epoch)

            # Show progress
            show_progress(epoch, epochs)
            time.sleep(0.1)

        # Notify completion
        notify("Training completed ✅")
```

---

## Atuin History Analysis

### Query MLflow Commands

```bash
# Search Atuin for MLflow commands
atuin search --limit 50 "mlflow"

# Get most recent MLflow command
atuin search --limit 1 "mlflow" | tail -n 1
```

### AI Agent Pattern Learning

```python
import subprocess

def get_mlflow_command_history():
    """Get MLflow commands from Atuin"""
    result = subprocess.run(
        ["atuin", "search", "--limit", "100", "mlflow"],
        capture_output=True,
        text=True
    )
    return result.stdout.strip().split("\n")

def suggest_next_command(last_command):
    """Suggest next command based on history"""
    history = get_mlflow_command_history()

    # Find what typically comes after last_command
    for i, cmd in enumerate(history):
        if cmd == last_command and i < len(history) - 1:
            return history[i + 1]

    return "mlflow experiments list"
```

---

## Zellij Integration

### Launch MLflow Workspace

```bash
# Start Zellij session for MLflow
zellij attach mlflow-workspace --create

# Within Zellij:
# - Ctrl+s, e: Edit scrollback in Helix
# - Ctrl+p: Toggle pane frames
# - Ctrl+t: New tab
```

### Create Persistent Session

```bash
# Start long-running experiment in Zellij
zellij attach experiment-2025-10-25 --create
mlflow run . --experiment-name long-training

# Terminal crashes? No problem:
zellij attach experiment-2025-10-25
# Session restored with 50K scrollback
```

---

## Terminal Capability Detection

```python
import os

def detect_terminal_features():
    """Detect what terminal features are available"""
    features = {
        "term": os.environ.get("TERM", ""),
        "term_program": os.environ.get("TERM_PROGRAM", ""),
        "colorterm": os.environ.get("COLORTERM", ""),
        "zellij": "ZELLIJ" in os.environ,
        "atuin": "ATUIN_SESSION" in os.environ,
        "title_disabled": os.environ.get("CLAUDE_CODE_DISABLE_TERMINAL_TITLE") == "1",
    }

    # Infer capabilities
    features["osc_support"] = (
        "ghostty" in features["term_program"].lower()
        or "xterm" in features["term"]
        or features["colorterm"] == "truecolor"
    )

    return features

# Usage
features = detect_terminal_features()
if features["osc_support"]:
    print("✅ OSC sequences supported")
if features["zellij"]:
    print("✅ Zellij session active")
if features["atuin"]:
    print("✅ Atuin history available")
```

---

## Complete Enhanced MLflow CLI Class

**See:** `/tmp/mlflow-cli-ai-agent-research/enhanced_mlflow_cli.py`

```python
from enhanced_mlflow_cli import TerminalEnhancedMLflow

cli = TerminalEnhancedMLflow(tracking_uri="http://localhost:5000")
cli.create_experiment("my-experiment")
cli.list_experiments()
cli.simulate_training(epochs=10)
```

---

## Testing

```bash
# Test terminal capabilities
bash /tmp/mlflow-cli-ai-agent-research/test-terminal-capabilities.sh

# Run demo
/usr/bin/python3 /tmp/mlflow-cli-ai-agent-research/enhanced_mlflow_cli.py

# Analyze history
/usr/bin/python3 /tmp/mlflow-cli-ai-agent-research/mlflow_history_analyzer.py
```

---

## Priority Implementation Order

1. **OSC 8 Hyperlinks** (50 LOC) → Highest impact
2. **ANSI Colors + Emoji** (30 LOC) → Immediate value
3. **OSC 52 Clipboard** (40 LOC) → Eliminates friction
4. **Progress Bars** (100 LOC) → Better UX
5. **JSON Hybrid Output** (150 LOC) → AI + Human friendly

---

## Key Environment Variables

```bash
TERM=xterm-ghostty                           # Terminal type
TERM_PROGRAM=ghostty                         # Terminal program
COLORTERM=truecolor                          # Color support
ZELLIJ=0                                     # Zellij active
ZELLIJ_SESSION_NAME=default-terrylica        # Session name
ATUIN_SESSION=019a1d55553f7b51909412f7...    # Atuin session
CLAUDE_CODE_DISABLE_TERMINAL_TITLE=1         # Title disabled
```

---

## User's Scrollback Config

From `/Users/terryli/.claude/CLAUDE.md`:

> **Zellij**: Crash recovery, balanced power-user setup (50K scrollback, 10K recovery)

```bash
# Access scrollback with editor
# In Zellij: Ctrl+s, then e
# Opens in Helix (user's editor)

# Or capture to file
zellij action write-scrollback /tmp/mlflow-logs.txt
```

---

## Resources

| Resource             | Location                                                            |
| -------------------- | ------------------------------------------------------------------- |
| **Full Report**      | `/tmp/mlflow-cli-ai-agent-research/TERMINAL_CAPABILITIES_REPORT.md` |
| **Demo Code**        | `/tmp/mlflow-cli-ai-agent-research/enhanced_mlflow_cli.py`          |
| **Test Script**      | `/tmp/mlflow-cli-ai-agent-research/test-terminal-capabilities.sh`   |
| **History Analyzer** | `/tmp/mlflow-cli-ai-agent-research/mlflow_history_analyzer.py`      |
| **User's CLAUDE.md** | `/Users/terryli/.claude/CLAUDE.md`                                  |

---

**Quick Start:** Copy the code snippets above and integrate into your MLflow CLI wrapper!
