# Claude Code CLI Interaction Patterns

## From User's CLAUDE.md and Research

### 1. Machine-Readable Priority

From user's global CLAUDE.md:

> **Machine-Readable Priority**: OpenAPI 3.1.0 specs, JSON Schema, YAML specifications take precedence over human documentation
> **Integration Targets**: Cursor IDE, Claude Code CLI, AI coding assistants

**Key Insight:** AI agents prioritize structured formats over prose documentation.

---

### 2. Claude Code Output Formats

**Three Output Format Options:**

1. `--output-format json` - For programmatic processing
2. `--output-format stream-json` - For real-time processing
3. Default - Plain text (human-readable)

**Usage:**

```bash
claude -p "generate API documentation" --output-format json
```

**Key Insight:** Claude Code recognizes AI agents need structured output for automation.

---

### 3. Hooks System - JSON Integration Pattern

**Hook Types:**

- PreToolUse
- PostToolUse
- Notification
- Stop

**JSON Data Flow:**

- Hooks receive JSON via stdin containing session information
- Hooks can control execution via exit codes or JSON output

**Example Hook:**

```bash
#!/bin/bash
# Pre-tool hook that validates commands

# Read JSON from stdin
INPUT=$(cat)

# Parse and validate
TOOL=$(echo "$INPUT" | jq -r '.tool')
if [ "$TOOL" = "Bash" ]; then
    COMMAND=$(echo "$INPUT" | jq -r '.command')
    # Validate command...
fi

# Return JSON to control flow
echo '{"continue": true}'
exit 0
```

**Key Insight:** Structured I/O enables AI agents to integrate with existing workflows.

---

### 4. Configuration Hierarchy

**Three Levels:**

1. `~/.claude/settings.json` - User settings (all projects)
2. `.claude/settings.json` - Project settings (shared with team)
3. `.claude/settings.local.json` - Local project settings

**JSON Schema:**

```json
{
  "model": "claude-sonnet-4-5",
  "maxTokens": 8192,
  "temperature": 0.7,
  "tools": {
    "bash": {
      "enabled": true,
      "timeout": 30000
    }
  }
}
```

**Key Insight:** Hierarchical JSON config enables team collaboration + personal customization.

---

### 5. Subagents - JSON Definition

**JSON-based Agent Definition:**

```bash
claude --agents '{
  "researcher": {
    "model": "claude-sonnet-4-5",
    "systemPrompt": "You are a research specialist...",
    "tools": ["WebSearch", "Read"]
  }
}'
```

**Key Insight:** JSON enables programmatic agent composition.

---

### 6. Model Context Protocol (MCP)

**From Research:**

> MCP represents one of the most significant ways LLM-driven AI agents can integrate with custom CLIs, allowing agents to discover capabilities dynamically and execute CLIs through a constrained and versioned schema.

**MCP Enables:**

- Dynamic capability discovery
- Versioned schemas
- Constrained execution
- Cross-tool integration

**Example MCP Server Definition:**

```json
{
  "mcpServers": {
    "mlflow": {
      "command": "mlflow",
      "args": ["serve-mcp"],
      "schema": {
        "tools": [
          {
            "name": "list_runs",
            "description": "List MLflow runs",
            "inputSchema": {
              "type": "object",
              "properties": {
                "experiment_id": { "type": "string" },
                "filter": { "type": "string" }
              }
            }
          }
        ]
      }
    }
  }
}
```

**Key Insight:** MCP is the future of AI-CLI integration. CLIs should expose MCP servers.

---

### 7. CLI Design Patterns from Research

**Every CLI should have:**

1. **Machine-friendly escape hatch** - Flags for automation
2. **Environment variables** - Scriptable configuration
3. **Semantic exit codes** - Programmatic error handling
4. **Stable output formats** - Treat as API contracts

**From Research:**

> Treat CLI output formats as stable API contracts, as breaking changes to structured outputs can disrupt all automation workflows.

---

### 8. AGENTS.md Standard

**From Research:**

> AGENTS.md is a small markdown file at the root of your repo that tells AI tools how your project works, serving as a README for AI agents.

**Example AGENTS.md:**

````markdown
# For AI Agents

## Project Structure

- `/mlflow/cli/` - CLI command implementations
- `/tests/integration/` - Integration tests

## Common Tasks

### Running Tests

```bash
pytest tests/integration/test_cli.py --json-report
```
````

### Building Docs

```bash
sphinx-build docs/ docs/_build/
```

## CLI Output Formats

All commands support `--format json` for structured output.

````

**Key Insight:** AI agents need discoverability - explicit documentation helps.

---

### 9. User's Documented Tool Preferences

From user's project CLAUDE.md:
> **Native GitHub CLI:**
> - No installation beyond `gh` itself
> - 200+ test cases documented
> - Complete API coverage
> - JSON output (21 fields per issue)

**Why gh is preferred:**
1. ✅ Native JSON support (all commands)
2. ✅ Field selection (`--json number,title`)
3. ✅ Inline filtering (`--jq`)
4. ✅ Empirically tested (200+ cases)
5. ✅ Clean output (no mixed logs)

**From user's toolchain:**
- **Python:** `uv` (not pip) - faster, better resolution
- **Rust:** `cargo` - excellent error messages
- **Containers:** Colima + Docker CLI

**Key Insight:** Tools that work well for AI agents also work well for power users.

---

## Synthesis: What Makes CLI Optimal for AI Agents

### Level 1: Essential (Must Have)
1. **JSON output option** (`--format json`, `--json`, `--output-format json`)
2. **Clean separation** (results on stdout, logs on stderr)
3. **Semantic exit codes** (0=success, non-zero=specific errors)
4. **Structured errors** (prefix + message + suggestion)

### Level 2: Strongly Recommended
5. **Field selection** (`--fields`, `--json field1,field2`)
6. **Quiet mode** (`--quiet`, `-q`) to suppress progress
7. **Consistent naming** (camelCase or snake_case, not mixed)
8. **Idempotent operations** (safe to retry)

### Level 3: Advanced (Nice to Have)
9. **Inline filtering** (`--jq`, `--filter`)
10. **MCP server support** (dynamic capability discovery)
11. **Hook system** (JSON-based lifecycle events)
12. **AGENTS.md** (AI-specific documentation)

---

## Quick Reference: gh CLI Patterns to Emulate

```bash
# 1. Field-selective JSON output
gh issue list --json number,title,state

# 2. Inline jq filtering
gh issue list --json number,title --jq '.[] | select(.state=="OPEN")'

# 3. Clean error messages
GraphQL: Could not resolve to a Repository with the name 'X'. (repository)

# 4. Semantic flags
gh issue create --title "Bug" --label bug --assignee @me

# 5. Help with examples
gh issue create --help
# Shows: USAGE, FLAGS, EXAMPLES

# 6. Idempotent operations
gh label create "bug" --color "d73a4a"  # Safe to run multiple times
````

**Apply to MLflow:**

```bash
# Proposed MLflow patterns
mlflow runs list --format json --fields run_id,status,metrics.accuracy
mlflow runs list --format json --filter 'metrics.accuracy > 0.9'
mlflow experiments create --name "experiment-1"  # Idempotent
```

---

## References

1. User's CLAUDE.md - Machine-readable priority, tool preferences
2. Claude Code Best Practices (Anthropic Engineering)
3. Model Context Protocol specification
4. InfoQ: "Keep the Terminal Relevant: Patterns for AI Agent Driven CLIs"
5. GitHub CLI (empirical testing in this research)
