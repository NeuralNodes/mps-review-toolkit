# Usage — examples

## Generate the corpus

See `LOAD-PROMPT.md` and `mps/export-via-mcp.md` (harness-independent MCP recipe). Core: adjust
`mps/export.java` and insert+run via MCP (three calls).

Configurable constants at the top of `export.java`:

| Constant | Meaning | Default |
|---|---|---|
| `OUT_DIR` | output dir (per project) | `SET_OUT_DIR_HERE` (set per run) |
| `SCOPE_MODULES` | modules; `{}` = all | `{}` (all) |
| `ASPECTS` | aspect suffixes | behavior, typesystem, constraints, structure, generator, intentions, actions, plugin, translator, dataFlow, feedback, migration, enumMigration, linguistics, projecthygiene, findUsages |

- **Full project:** `SCOPE_MODULES = {}` (all modules). Note: renders thousands of roots on the EDT;
  may keep the MPS UI busy briefly. Start with a subset if needed.
- **Behavior only:** `ASPECTS = {"behavior"}`.
- **Aspect models** are named `<language>.<aspect>` (e.g. `regelspraak.typesystem`); generator models
  `…templates@generator`. The filter covers both.

When done: `EXPORT_DONE files=N errors=M out=…` in `idea.log` (grep `EXPORT_`).

## Search (offline)

```bash
cd <TOOLKIT_DIR>   # the directory where the toolkit lives (where LOAD-PROMPT.md is)

# corpus overview
python3 bin/corpus-grep.py --list

# regex with node-ref linkage
python3 bin/corpus-grep.py "someMethod"
python3 bin/corpus-grep.py "getEnum.*==" --module somelanguage
python3 bin/corpus-grep.py "catch" --files

# literal, case-insensitive
python3 bin/corpus-grep.py "TODO" --literal -i

# node ref of a file
python3 bin/corpus-grep.py --ref somelanguage/somelanguage.behavior/SomeConcept_Behavior.txt

# another corpus (another project)
python3 bin/corpus-grep.py "pattern" --corpus cache/<project>/export
```

Or plainly:
```bash
grep -rn "someMethod" cache/<project>/export/
rg "getEnum" cache/<project>/export/ -l
```

`corpus-grep.py` auto-detects the corpus under `cache/` (a single `cache/export` or a single
`cache/<project>/export`); with several projects, pass `--corpus`.

## Web interface

For interactive searching/browsing (no terminal needed):

```bash
python3 bin/corpus-scan.py                         # generate findings.json (for the Findings tab)
python3 bin/corpus-web.py                          # http://localhost:8765
python3 bin/corpus-web.py --corpus cache/<project>/export --port 8765
python3 bin/corpus-web.py --project /path/to/mps/project   # for 'Open in MPS' (else auto-detect)
python3 bin/corpus-web.py --mcp-url http://127.0.0.1:64342/stream  # MCP port is IDE-bound
python3 bin/corpus-web.py --host 0.0.0.0           # expose on the network (careful)
```

- **Search** tab: regex or literal, filter by module/concept, highlighted hits; click a hit to view.
- **Browse** tab: module → model → root tree; click a root to view.
- **Findings** tab: logic-pattern findings from `corpus-scan.py` (empty/swallowing/stacktrace-only/
  broad catches, TODO/FIXME, constant ifs, debug prints, hardcoded colors), each with a severity
  (P1/P2/P3); filter by pattern/severity/module; click to view the node.
- **Viewer**: full PLAIN TEXT with line numbers, syntax highlighting, and a clickable method outline;
  the match line is highlighted and scrolled into view.
- **Open in MPS**: opens the node in the MPS editor via the MCP server (`mps_mcp_open_node`). The
  project is auto-detected from the open projects, or set with `--project`. Every hit/root also has
  a **copy node ref** button for the MPS Console.

Read-only, Python 3 stdlib only, localhost by default. Reads the same corpus as `corpus-grep.py`.
'Open in MPS' needs the MPS MCP server running; the rest works without MCP.

## From hit to model

Every hit shows `└─ r:<model>(<name>)/<id>  [Concept]`. Use that node ref:
```
mps_mcp_print_node(nodeReference=<ref>, format="JSON" or "PLAIN TEXT")
mps_mcp_query_nodes(operation="GET_TYPE", parameters={"nodeReference": <operand-ref>})
mps_mcp_check_root_node_problems(nodeReference=<ref>)
```
Editing: `mps_mcp_update_node` / `alter_nodes` — **never** the `.mps` XML or the corpus files
(they are read-only projections; regeneration overwrites them).

## Review patterns (worked example: ALEF, open source)

```bash
# reference equality on objects (note: enum == is canonical, not a bug — see GOTCHAS)
python3 bin/corpus-grep.py "== " --module regelspraak
# empty/swallow catches
python3 bin/corpus-grep.py "catch" --files
# division by a variable denominator
python3 bin/corpus-grep.py "/ [a-z]"
# TODO/FIXME
python3 bin/corpus-grep.py "TODO|FIXME"
```

## Freshness

The corpus is a snapshot. Regenerate after model changes or MAKE. `source_gen` (generated Java) is
an alternative reading surface for BL code; the corpus also covers the declarative aspects.
