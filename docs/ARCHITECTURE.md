# Architecture — where does what run?

Three places, all on the same machine:

## 1. MPS (the IDE) — produces the text

- Already running as a desktop process; the MCP server is built in (`http://127.0.0.1:<port>/stream`).
- The export script `mps/export.java` is inserted as a **console command** into MPS
  (`mps_mcp_parse_java_and_insert`, `featureKind: STATEMENTS`, `insert.mode: console`) and
  executed (`mps_mcp_run_console_command`). It runs **inside the MPS process**, on the EDT,
  with model access.
- Render API (discovered from the MCP source, `JetBrainsMPSNodeMcpToolset`):
  ```java
  HeadlessEditorComponent hec = new HeadlessEditorComponent(root, repository);
  String text = hec.getRootCell().renderText().getText();   // getText(), not toString()!
  ```
  `jetbrains.mps.editor.runtime.HeadlessEditorComponent` (lib/mps-editor.jar) builds the editor
  cells headlessly; `EditorCell.renderText()` → `TextBuilder` → `.getText()` yields the PLAIN TEXT
  editor notation. This is exactly what `mps_mcp_print_node format="PLAIN TEXT"` does.
- The script iterates `repository.getModules()` → models → roots, filters by
  `ASPECTS`/`SCOPE_MODULES`, renders each root and writes with `java.nio.Files.write`.
- **Repository obtained generically** (no project-specific classes):
  `ProjectHelper.getProjectRepository(ProjectManager.getInstance().getOpenProjects()[0])`.
  In standalone MPS the open project is an IntelliJ `ProjectImpl` (not an `MPSProject`);
  `ProjectHelper` bridges to it. Verified working.

## 2. The agent/harness — orchestrates (MCP)

- Calls the MCP tools (insert/run/log) via the recipe in `mps/export-via-mcp.md`.
  Works in any harness with MPS-MCP (pi, Claude Code, Cursor, …); match on the stable suffix
  `mps_mcp_*`, not the client prefix.
- Adjusts `mps/export.java` per project (OUT_DIR / SCOPE_MODULES / ASPECTS).
- Reads `idea.log` for `EXPORT_DONE files=… errors=…`.

## 3. Disk — the corpus + offline search

- `cache/<project>/export/<module>/<model>/<root>.txt` — the PLAIN TEXT per root.
- `manifest.json` — array of `{file, ref, concept, module, model, name}`; links each file to its
  **node reference** (`r:<model-uuid>(<model>)/<node-id>`).
- `bin/corpus-grep.py` greps the corpus offline and shows the node ref per hit.
  No MCP needed; runs in bash/python.

## Data flow

```
export.java ──insert──► MPS console ──run──► HeadlessEditorComponent.renderText().getText()
                                              │
                                              ▼  Files.write
                              cache/<project>/export/…/*.txt + manifest.json
                                              │
                                              ▼  grep / corpus-grep.py
                                         hit + node ref
                                              │
                                              ▼  MCP (print_node / query_types / edit)
                                         verification / fix in the model
```

## Why not parse the XML?

`.mps` XML uses opaque IDs for concepts/properties/links; semantic reading requires an ID→name
resolver, and editing corrupts models. The `HeadlessEditorComponent` route yields the real,
readable editor notation without those drawbacks, and covers all aspects (not just BL).

## Why not TextGen?

TextGen (`jetbrains.mps.lang.textGen`) is a per-language defined serialization. Many DSLs have no
TextGen (projectional-only) — e.g. the ALEF core languages (an open-source worked example); only
output languages (html/json/xml) define it. The editor projection via `HeadlessEditorComponent`
works for any language with an editor — so it is the universal route.
