# Architectuur — waar draait wat?

Drie plekken, allemaal op dezelfde machine:

## 1. MPS (de IDE) — levert de tekst

- Draait al als desktop-proces; de MCP-server is ingebouwd (`http://127.0.0.1:<poort>/stream`).
- Het export-script `mps/export.java` wordt als **console-commando** in MPS geïnsert
  (`mps_mcp_parse_java_and_insert`, `featureKind: STATEMENTS`, `insert.mode: console`) en
  uitgevoerd (`mps_mcp_run_console_command`). Het draait **in het MPS-proces**, op de EDT,
  met model-toegang.
- Render-API (ontdekt uit de MCP-bron, `JetBrainsMPSNodeMcpToolset`):
  ```java
  HeadlessEditorComponent hec = new HeadlessEditorComponent(root, repository);
  String text = hec.getRootCell().renderText().getText();   // getText(), niet toString()!
  ```
  `jetbrains.mps.editor.runtime.HeadlessEditorComponent` (lib/mps-editor.jar) bouwt headless
  de editor-cellen; `EditorCell.renderText()` → `TextBuilder` → `.getText()` geeft de
  PLAIN TEXT-editor-notatie. Dit is exact wat `mps_mcp_print_node format="PLAIN TEXT"` doet.
- Het script iterereert `repository.getModules()` → modellen → roots, filtert op
  `ASPECTS`/`SCOPE_MODULES`, rendert elke root en schrijft met `java.nio.Files.write`.
- **Repository generiek opgehaald** (geen project-specifieke classes):
  `ProjectHelper.getProjectRepository(ProjectManager.getInstance().getOpenProjects()[0])`.
  In MPS standalone is het open project een IntelliJ `ProjectImpl` (géén `MPSProject`);
  `ProjectHelper` brugt ernaar. Werkend geverifieerd.

## 2. De agent/harness — orchestreert (MCP)

- Roept de MCP-tools aan (insert/run/log) via het recept in `mps/export-via-mcp.md`.
  Werkt in élke harness met MPS-MCP (pi, Claude Code, Cursor, …); match op de stabiele
  suffix `mps_mcp_*`, niet op de client-prefix.
- Past `mps/export.java` aan per project (OUT_DIR / SCOPE_MODULES / ASPECTS).
- Leest `idea.log` voor `EXPORT_DONE files=… errors=…`.

## 3. Schijf — de corpus + offline zoeken

- `cache/<project>/export/<module>/<model>/<root>.txt` — de PLAIN TEXT per root.
- `manifest.json` — array van `{file, ref, concept, module, model, name}`; koppelt elk
  bestand aan zijn **node-reference** (`r:<model-uuid>(<model>)/<node-id>`).
- `bin/corpus-grep.py` grept offline over de corpus en toont per treffer de node-ref.
  Geen MCP nodig; werkt in bash/python.

## Dataflow

```
export.java ──insert──► MPS-console ──run──► HeadlessEditorComponent.renderText().getText()
                                              │
                                              ▼  Files.write
                              cache/export/…/*.txt + manifest.json
                                              │
                                              ▼  grep / corpus-grep.py
                                         treffer + node-ref
                                              │
                                              ▼  MCP (print_node / query_types / edit)
                                         verificatie / fix in het model
```

## Waarom niet de XML parsen?

`.mps`-XML gebruikt opaque IDs voor concepten/properties/links; semantisch lezen vereist een
ID→naam-resolver, en bewerken corrupt modellen. De `HeadlessEditorComponent`-route levert de
echte, leesbare editor-notatie zonder die nadelen, en dekt alle aspecten (niet alleen BL).

## Waarom niet TextGen?

TextGen (`jetbrains.mps.lang.textGen`) is een per-taal gedefinieerde serialisatie. De ALEF-kern-DSLs
hebben géén TextGen (projectional-only); alleen output-talen (html/json/xml) hebben het. De
editor-projectie via `HeadlessEditorComponent` werkt voor élke taal met een editor — dus ook ALEF.
