# Load prompt — MPS Review Toolkit (harness- and location-independent)

Paste the block below into any agent/harness with MPS-MCP (pi, Claude Code, Cursor, …).
The toolkit can live anywhere (cloned, shared, another machine). **`TOOLKIT_DIR` = the absolute
directory containing this `LOAD-PROMPT.md`** — the agent derives it from this file's location
and substitutes `<TOOLKIT_DIR>` everywhere. No hardcoded paths.

---

```
TOOLKIT_DIR = the absolute directory of this LOAD-PROMPT.md file (the toolkit root).
Read <TOOLKIT_DIR>/README.md, <TOOLKIT_DIR>/docs/USAGE.md and <TOOLKIT_DIR>/docs/GOTCHAS.md.
This toolkit gives you grep-able access to MPS models via a PLAIN TEXT corpus.

1. Verify the MPS-MCP connection: mps_mcp_list_open_projects. Use the open project's
   mpsProjectBaseDirectory as projectPath on EVERY MCP call; call it PROJECT_PAD and the
   project name PROJECT_NAME.
   (No project open? Ask the user to start MPS / open the project.)
   Tool names differ per harness; match on the stable suffix mps_mcp_*.

2. Generate the corpus for this project (see <TOOLKIT_DIR>/mps/export-via-mcp.md):
   a. Edit <TOOLKIT_DIR>/mps/export.java:
      - OUT_DIR = <TOOLKIT_DIR>/cache/<PROJECT_NAME>/export   (absolute directory)
      - SCOPE_MODULES = {} for all modules, or a subset
      - ASPECTS = the desired aspects (the default is good for code review)
   b. Three MCP calls:
      - mps_mcp_parse_java_and_insert: parameters={code:<contents of export.java>,
        featureKind:"STATEMENTS", insert:{mode:"console"}}  (parameters as a JSON string;
        no import/package declarations in the code)
      - mps_mcp_run_console_command
      - mps_mcp_read_ide_log: grep "EXPORT_" → expect "EXPORT_DONE files=… errors=…"
   c. Check: python3 <TOOLKIT_DIR>/bin/corpus-grep.py --list

3. Analyze offline over the corpus (no MCP needed):
   - python3 <TOOLKIT_DIR>/bin/corpus-grep.py PATTERN [--module X --concept Y --files --literal]
   - or plain grep/rg over <TOOLKIT_DIR>/cache/<PROJECT_NAME>/export/
   Every hit shows the node reference (manifest.json) for precise MCP verification.

4. For deep verification/editing: MCP on the node refs — mps_mcp_print_node (PLAIN TEXT/JSON),
   mps_mcp_query_nodes GET_TYPE, mps_mcp_check_root_node_problems. Editing: only via MCP,
   never the .mps XML or the corpus files (read-only projections).

Key gotchas (see docs/GOTCHAS.md):
- renderText().getText()  (NOT toString() → object hash)
- SModel.getModelName() returns String (not SModelName); compare directly
- console Java: fully-qualified names, NO import/package declarations
- repository generically: ProjectHelper.getProjectRepository(ProjectManager…getOpenProjects()[0])
- the find-usages index does NOT index statement-level concepts (CatchClause/TryCatchStatement)
- enum == in MPS is canonical identity (getEnum == getMember) → not a bug

Then give a short summary of the corpus (modules/models/roots) and wait for my instruction.
```

---

## Quick variant (corpus already exists)

```
TOOLKIT_DIR = the absolute directory of this LOAD-PROMPT.md file.
Read <TOOLKIT_DIR>/README.md and <TOOLKIT_DIR>/docs/GOTCHAS.md.
The MPS review corpus is in <TOOLKIT_DIR>/cache/<PROJECT_NAME>/export/ (pick the project dir).
Use <TOOLKIT_DIR>/bin/corpus-grep.py (or grep) to search the models; every hit has a node
reference for MCP verification. Verify the MCP connection (mps_mcp_list_open_projects) and
wait for my instruction.
```

## Reviewing with the user (harness workflow)

The toolkit has a shared review format (`review.json`) that both the web UI and the harness read/write.
See `<TOOLKIT_DIR>/docs/REVIEW-FORMAT.md`. To review findings *with* the user:

```
1. python3 <TOOLKIT_DIR>/bin/corpus-scan.py            # findings.json (if not present)
   python3 <TOOLKIT_DIR>/bin/corpus-review.py init     # review.json
2. python3 <TOOLKIT_DIR>/bin/corpus-review.py list --status open
   Present the findings as a numbered checklist using their IDs (F-001 …), with severity + hint.
   Ask the user which are real defects vs false positives.
3. Record the answers:
   python3 <TOOLKIT_DIR>/bin/corpus-review.py mark F-XXX confirmed --severity P1 --note "…" --by <user>
   python3 <TOOLKIT_DIR>/bin/corpus-review.py mark F-YYY false-positive --note "…"
4. python3 <TOOLKIT_DIR>/bin/corpus-review.py summary
   python3 <TOOLKIT_DIR>/bin/corpus-review.py export --out report.md
```

The user can also mark findings in the web UI (Findings tab); you read the same review.json.
Hints flag likely false positives (commented catches, JavaScript, validators). The scan is
pattern-based, so the review step is where findings become confirmed defects or false positives.

## Notes

- The toolkit is **location-independent**: clone/place it anywhere, `TOOLKIT_DIR` follows from the location.
- **Harness-independent**: any agent with MPS-MCP; match on the `mps_mcp_*` suffix.
- **Project-independent**: `export.java` uses no project-specific classes; a separate
  `cache/<PROJECT_NAME>/export/` per project.
- `mps/export.java` is the only thing you adjust per run (OUT_DIR / SCOPE_MODULES / ASPECTS).
- Regenerate after model changes or MAKE; the corpus is a snapshot.
- Without MCP: a user can run export.java in the MPS Console (see export-via-mcp.md).
- For humans: `python3 <TOOLKIT_DIR>/bin/corpus-web.py` serves a search/browse web UI at
  http://localhost:8765 over the same corpus (copy node refs to find them back in MPS).
