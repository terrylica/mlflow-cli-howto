# CLI Design Patterns & Terminal Capabilities

**Intent**: Document CLI design best practices and terminal enhancements.

## AI-Friendly CLI Characteristics

**Gold Standard**: GitHub CLI (`gh`)

### 8 Essential Characteristics

1. **JSON Output Everywhere**: `--json` flag on all commands
2. **Inline Filtering**: `--jq` for JSON processing without external tools
3. **Consistent Error Handling**: Structured error messages, clear exit codes
4. **Progressive Disclosure**: Help shows common cases first, advanced later
5. **Smart Defaults**: Sensible behavior without flags
6. **Composability**: Commands pipe well with Unix tools
7. **Authentication Abstraction**: Hidden credential management
8. **Clear Intent**: Command names describe action, not implementation

### MLflow CLI Score: 7/8

- ✅ JSON output (5 commands)
- ❌ No inline filtering (use external `jq`)
- ✅ Consistent error handling
- ✅ Progressive disclosure
- ✅ Smart defaults
- ✅ Composability
- ✅ Authentication via env vars
- ✅ Clear intent

## Terminal Enhancement Patterns

### OSC 8: Clickable Links

```bash
# Make MLflow URLs clickable (Cmd+click in Ghostty)
printf '\e]8;;http://mlflow.example.com:5000\e\\MLflow Instance\e]8;;\e\\\n'
```

**Status**: Validated in Ghostty 1.2.3 + Zellij 0.40.1

### OSC 52: Clipboard Integration

```bash
# Copy to clipboard over SSH
printf "\e]52;c;$(echo -n "$text" | base64)\e\\"
```

**Use case**: Copy run IDs, experiment names without mouse

### ANSI 256 Colors

```python
# Color-coded status indicators
console.print("[green]✅ Success[/green]")
console.print("[red]❌ Error[/red]")
console.print("[yellow]⚠️ Warning[/yellow]")
```

## Command Complexity Reduction

### Before: 219 characters

```bash
doppler run --project claude-config --config dev -- bash -c 'export MLFLOW_TRACKING_URI="http://$MLFLOW_USERNAME:$MLFLOW_PASSWORD@$MLFLOW_HOST:$MLFLOW_PORT" && uvx mlflow experiments search'
```

### After: 24 characters (9× reduction)

```bash
mlflow-agent experiments
```

**Abstraction Benefits**:

- Hide Doppler integration
- Hide credential reconstruction
- Hide MLflow CLI invocation
- Expose high-level operations

## Interactive Feedback Patterns

### Progress Indicators

```python
for i, run_id in enumerate(run_ids, 1):
    print(f"  [{i}/{len(run_ids)}] Fetching {run_id[:8]}...", end='\r')
```

### Observability Logging

```bash
console_err.print(f"[dim]Using environment: {env_name}[/dim]")
console_err.print(f"[dim]Discovered {count} experiment(s)[/dim]")
```

**Intent**: Log metadata to stderr, results to stdout

## Archived Analysis

Detailed analysis archived in `archive/cli-analysis/`:

- `AI_FRIENDLY_CLI_DESIGN_GUIDELINES.md` - 12 CLI characteristics
- `claude_code_patterns.md` - Claude Code integration patterns
- `cli_comparison_analysis.md` - GitHub CLI vs MLflow CLI
- `INTERACTIVE_FEEDBACK_PATTERNS.md` - User feedback patterns
- `TERMINAL_CAPABILITIES_REPORT.md` - OSC sequence validation
- `TERMINAL_INTEGRATION_SUMMARY.md` - Terminal compatibility matrix

## Related Documentation

- **`RESEARCH.md`** - MLflow CLI research findings
- **`ONBOARDING.md`** - Team onboarding guide
- **`QUICK_START.md`** - Quick start guide
