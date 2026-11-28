# MPS Review Toolkit

Grep-able access to JetBrains MPS models for code review and analysis — **branch-, harness- and location-independent**.

## Get started (for colleagues)

Requires: JetBrains MPS with the MCP server enabled, any agent/harness that speaks MPS-MCP
(pi, Claude Code, Cursor, …), and Python 3 for the grep helper.

1. **Clone:**
   ```bash
   git clone https://github.com/NeuralNodes/mps-review-toolkit.git
   cd mps-review-toolkit
   ```
2. **Open your MPS project** in MPS (MCP server connected).
3. **Paste `LOAD-PROMPT.md`** into your harness. The agent will verify the MCP connection,
   generate the corpus for the open project (`mps/export.java` via three MCP calls), and
   summarize it. `TOOLKIT_DIR` follows from where you cloned — no paths to edit by hand.
4. **Search offline:**
   ```bash
   python3 bin/corpus-grep.py "someMethod"
   python3 bin/corpus-grep.py --list
   grep -rn "catch" cache/<project>/export/
   ```
5. Every hit shows a **node reference** → use it for precise MCP verification/editing.

No harness/MCP? Run `mps/export.java` directly in the MPS Console (Tools ▸ Console), then grep
the corpus. See `docs/USAGE.md` for details and `docs/GOTCHAS.md` for pitfalls.

## The problem

MPS models are opaque XML (`.mps`); you cannot grep them like source code. Every inspection via
the MCP tools costs a round-trip (and the find-usages index does not index statement-level
concepts). That makes broad discovery and logic reading slow and friction-heavy.

## The solution

A **text mirror of the models**: a console script runs *inside MPS*, renders every root
to its **PLAIN TEXT editor projection** (via `HeadlessEditorComponent`), and writes it to a
grep-able corpus on disk. You then search/read offline like ordinary source code, with node
references to jump into MCP precisely.

```
MPS (IDE, already running)  ──renderText().getText()──►  cache/<project>/export/<module>/<model>/<root>.txt
   ▲                                                          │
   │ MCP (insert + run console script)                        │ grep / read (offline)
   │                                                          ▼
agent/harness (MCP)  ◄───────────────────────────────  bin/corpus-grep.py  (hit → node ref)
```

## Structure

```
mps-review-toolkit/
├── README.md            this file
├── LOAD-PROMPT.md       ★ paste this into a harness to load the toolkit (any project/branch)
├── bin/
│   ├── corpus-grep.py   grep the corpus + node-ref linkage (offline, no MCP)
│   ├── corpus-scan.py   scan the corpus for logic patterns → findings.json
│   ├── corpus-import-review.py  extract verified findings from a review .md → review.json
│   ├── corpus-review.py manage review state (mark/export); harness-friendly CLI
│   ├── mcp-call.py      minimal MPS MCP client CLI (for harnesses without native MCP)
│   └── corpus-web.py    local web interface (search / browse / findings / view)
├── web/
│   └── index.html       the single-page web app served by corpus-web.py
├── mps/
│   ├── export.java      the console export script (runs inside MPS; configurable)
│   └── export-via-mcp.md harness-independent MCP recipe (insert + run + verify)
├── docs/
│   ├── ARCHITECTURE.md  how it works, where it runs
│   ├── USAGE.md         usage + examples
│   ├── REVIEW-FORMAT.md the shared review.json format + harness workflow
│   └── GOTCHAS.md       the discovered MCP/API pitfalls (read this!)
└── cache/
    └── <project>/export/  the corpus (generated, do not commit)
```

## Quickstart

1. **Read `LOAD-PROMPT.md`** and paste it into your harness (any agent with MPS-MCP).
2. The agent generates the corpus for the open project (via `mps/export.java` + MCP).
3. Search offline:
   ```bash
   python3 bin/corpus-grep.py "someMethod"
   python3 bin/corpus-grep.py "getEnum.*==" --module somelanguage
   python3 bin/corpus-grep.py --list
   grep -rn "catch" cache/<project>/export/
   ```
4. Every hit shows the **node reference** → use it for MCP verification/editing.

## Web interface (for humans)

Prefer clicking to typing? Run the local web app over the corpus:

```bash
python3 bin/corpus-web.py                 # auto-detect corpus, http://localhost:8765
python3 bin/corpus-web.py --corpus cache/<project>/export --port 8765
```

Open **http://localhost:8765**. You get:
- **Search** — regex/literal across the corpus, filter by module/concept, highlighted hits.
- **Browse** — a module → model → root tree.
- **Findings** — a review dashboard with two sources: **scan** (logic-pattern findings from
  `corpus-scan.py`: catches, TODO/FIXME, debug prints, hardcoded colors, with hints) and **review**
  (the verified findings imported from a review document via `corpus-import-review.py`, e.g. B1–B17,
  BL-1…BL-11, with their full descriptions). Filter by source/severity/status/module; click a review
  finding to read its full description, or a scan finding to view the code. Mark status/severity/note
  and export a report.
- **Viewer** — the full PLAIN TEXT projection with line numbers, **syntax highlighting**, and a
  clickable **method outline**.
- **Open in MPS** — a button that opens the node directly in the MPS editor (via the MCP server;
  auto-detects the open project, or pass `--project`). Plus **copy node ref** for the MPS Console.

Dependency-free (Python 3 stdlib), read-only, binds to localhost by default. It reads the same
corpus as `corpus-grep.py`; regenerate the corpus to refresh.

## Why render inside MPS instead of parsing the XML?

- `.mps` XML uses opaque IDs; semantic reading is impossible, editing corrupts models.
- `HeadlessEditorComponent.getRootCell().renderText().getText()` gives the **real editor notation**,
  faithful to the model, for every aspect (behavior, typesystem, constraints, structure, generator, …).
- One console trigger renders everything in-process (fast, no per-node HTTP).

## Why not TextGen?

TextGen (`jetbrains.mps.lang.textGen`) is a per-language defined serialization. Many DSLs (e.g. the
ALEF core languages, an open-source example) have **no TextGen** — they are projectional-only. The
editor projection via `HeadlessEditorComponent` works for any language with an editor, so it is the
universal route.

## Limits

- **Read-only mirror** for analysis; editing stays via MCP (the model is the source of truth).
- Snapshot: regenerate after model changes / MAKE.
- Coverage = the chosen `ASPECTS` / `SCOPE_MODULES` (default: code-bearing aspects).
- For BL Java, `source_gen` is also readable; the corpus mainly adds the declarative aspects.

See `docs/USAGE.md` for details and `docs/GOTCHAS.md` for the pitfalls.
