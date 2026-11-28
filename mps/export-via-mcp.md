# Export via MCP — harness-independent recipe

Generate the corpus with **three MCP calls**. This works in any harness that talks to the MPS-MCP
server (pi, Claude Code, Cursor, a custom MCP client, …). Only the tool-name prefix differs per
client; the stable suffix is `mps_mcp_*`.

| Harness | Example tool name |
|---|---|
| pi | `mcp__mps__mps_mcp_parse_java_and_insert` |
| Claude Code / generic | `mcp__mps__mps_mcp_parse_java_and_insert` (or the client's chosen prefix) |

Match on the **stable suffix** `mps_mcp_*`, not the prefix.

## Requirements

- MPS running with the target project open; the MCP server connected.
- `projectPath` = the `mpsProjectBaseDirectory` from `mps_mcp_list_open_projects` (on every call).
- No project-specific imports needed: `export.java` obtains the repository generically via
  `ProjectHelper.getProjectRepository(ProjectManager…getOpenProjects()[0])`.

## The three calls

### 1. Insert the export script as a console command

Tool: `mps_mcp_parse_java_and_insert`
```json
{
  "projectPath": "<PROJECT_PAD>",
  "parameters": {
    "code": "<contents of mps/export.java>",
    "featureKind": "STATEMENTS",
    "insert": { "mode": "console" }
  }
}
```
- `parameters` is a **JSON string** per the MCP schema (serialize the object).
- `featureKind: STATEMENTS` → wrapped as a `BLCommand`; `insert.mode: console` → replaces the console input.
- **No `import`/`package`** in the code; fully-qualified names (see GOTCHAS).
- Success: `ok: true`, no `warnings` about unresolved names.

### 2. Run the console command

Tool: `mps_mcp_run_console_command`
```json
{ "projectPath": "<PROJECT_PAD>" }
```
- Executes asynchronously (renders all roots in-process, writes the corpus).
- The response contains `executed: true`; read the result in step 3.

### 3. Verify

Tool: `mps_mcp_read_ide_log`
```json
{ "projectPath": "<PROJECT_PAD>", "sinceMinutes": 3, "minLevel": "INFO", "grep": "EXPORT_" }
```
- Expect: `EXPORT_DONE files=N errors=M out=…`.
- On compile errors: `minLevel: "WARN"` shows SEVERE lines with the generated `Main.java` line numbers.

## Configure export.java per run

Adjust the constants at the top:
- `OUT_DIR` → `<TOOLKIT_DIR>/cache/<PROJECT_NAME>/export` (absolute directory)
- `SCOPE_MODULES` → `{}` (all modules) or a subset
- `ASPECTS` → desired aspects

## No native MCP tools? Use the CLI bridge

If your harness has no built-in MCP/codemode, call the tools from a shell with `bin/mcp-call.py`:

```bash
python3 bin/mcp-call.py --list                          # available tools
python3 bin/mcp-call.py mps_mcp_parse_java_and_insert --args-file insert-args.json --project /path/to/project
python3 bin/mcp-call.py mps_mcp_run_console_command '{}' --project /path/to/project
python3 bin/mcp-call.py mps_mcp_read_ide_log '{"grep":"EXPORT_","minLevel":"INFO","sinceMinutes":3}' --project /path/to/project
```

It auto-discovers the endpoint (`--url` > `~/.pi/agent/mcp.json` > `ss -tlnp | grep -i mps` > default
`http://127.0.0.1:64342/stream`). The port is IDE-bound and changes per MPS restart. See
`docs/GOTCHAS.md` → "Harness-independent MCP access".

## Without a harness / MCP (manual)

`export.java` is valid console Java (FQN, no imports). A user can place its contents in the
**MPS Console** (Tools ▸ Console) and run with Ctrl+Enter — no MCP needed. The projectional editor
does not always accept large Java blocks via paste; the MCP route (step 1) is the reliable insert
method. Afterwards the corpus is just grep-able.

## pi codemode (optional example)

In pi you can do the above in a single codemode script (`tools["mcp__mps__mps_mcp_…"]({…})`).
That is a convenience, not a requirement — any MCP client can make the three calls.
