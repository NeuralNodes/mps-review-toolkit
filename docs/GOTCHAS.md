# Gotchas — the discovered pitfalls (read this before debugging)

## Render API

- **`renderText().getText()`, NOT `toString()`.** `EditorCell.renderText()` returns a
  `TextBuilder`; `.toString()` gives the object hash (`TextBuilderImpl@1382c7a7`, 53 chars),
  `.getText()` gives the real text. Symptom of the mistake: corpus files of ~53 chars containing
  `TextBuilderImpl@…`, grep finds nothing.
- **`HeadlessEditorComponent(SNode, SRepository)`** (lib/mps-editor.jar) is the headless renderer;
  `.getRootCell().renderText().getText()`. Runs on the EDT (the console context is EDT).
- `SNode.getPresentation()` gives a meaningful root name (e.g. `SomeConcept_Behavior`);
  `getName()` is often null for ConceptBehavior roots. Use the presentation for file names.

## Console Java via `parse_java_and_insert`

- **`featureKind: STATEMENTS` accepts NO `import`/`package` declarations.** Use fully-qualified
  names; they resolve against the console imports + module deps.
- **Importing classes into the console:** `mps_mcp_model_dependency(modelReference="console",
  targetModels=[…])` for project-specific classes. Platform classes (HeadlessEditorComponent,
  openapi, ProjectHelper, ProjectManager) resolve via the console's module deps — no import needed.
  The generic repository accessor therefore needs no project-specific imports.
- **`SModel.getModelName()` returns `String`** (the model name); `SModel.getName()` returns
  `SModelName`. Do not swap them: `getModelName().getSimpleName()` → `UnknownInstanceMethodCall`
  → `<!TextGen not found!>` in the generated Java → compile errors (`';' expected`,
  `unclosed character literal`). Compare directly: `"somelanguage.behavior".equals(md.getModelName())`.
- **Clean model ≠ generated Java compiles.** The checker can report 0 problems while the generated
  console Java fails (e.g. due to an UnknownInstanceMethodCall). Check `idea.log` for SEVERE compile
  errors after running.
- `insert.mode: console` replaces the console input; `run_console_command` executes asynchronously.
  Read the result via `get_console_history(includeResponses=true)` or `idea.log` (System.out → STDOUT).

## Repository accessor (generic)

- **Generic repository:** `jetbrains.mps.ide.project.ProjectHelper.getProjectRepository(
  com.intellij.openapi.project.ProjectManager.getInstance().getOpenProjects()[0])`. In standalone
  MPS the open project is an IntelliJ `ProjectImpl` — `instanceof MPSProject` is **false**; use
  `ProjectHelper` (not a direct cast). `MPSProject` has no `getInstance(Project)`.

## MCP parameter shapes

- `parameters` = a JSON **string** (not an object) for query_nodes/query_types/alter_nodes/parse_java.
- `conceptRefs` / `modules` / `names` / `targetModels` = string-of-array (a JSON array as a string).
- `search_concepts` uses **`searchTexts`** (not `searchStrings`/`query`).
- `get_concept_details detail:"shape"` omits role names/sourceNodes; use full detail for sourceNodes.
- `check_root_node_problems`: `nodeReference` accepts a node, model AND module ref; `perRoot=true`
  gives rows per model/root with `messages` (severity/message/count/node).
- `print_node` `format` is `"PLAIN TEXT"` (with a **space**, not `PLAIN_TEXT`); also `JSON` / `HTML`.
- `query_nodes`: `operation` is a **top-level** argument; the rest goes in `parameters`. FIND_INSTANCES
  rejects `names`; filter by property with `propertyFilter:{"name":...,"value":...}`.
- `read_ide_log`: `lines` tails the raw log **before** grep; it does not cap the number of matched
  records (so `lines:5` and `lines:20` can return the same matches).
- `check_root_node_problems` on a **root** with `perRoot:true` can report "no problems" while a warning
  lives on a **descendant leaf** node (e.g. a cast). To surface it, check the specific child node ref.
- `resolve_default_corpus()` (used by the CLI tools when `--corpus` is omitted) **exits** if several
  corpora exist under `cache/`. Always pass `--corpus` when you have more than one.
- `mps_mcp_list_open_projects` itself may demand `projectPath`; without it the error text lists the
  open projects (use that path). Chicken-and-egg, rescued by the error message.
- `parse_java_and_insert` may report **benign** checker errors on insert (e.g. `Paths.get` overload
  "string is not a subtype of java.net.URI", "Incompatible method signature"). These are harmless if
  the script then runs and logs `EXPORT_DONE`.
- *(pi-specific, optional)* codemode `store()` has a **256 KB limit**; write large results to files.
  codemode has **no `setTimeout`/timers**; handle async via successive calls. Other harnesses do not
  have these limitations.

## Harness-independent MCP access (no native MCP tools)

Not every harness has built-in MCP/codemode. The toolkit ships a CLI bridge so any agent with a
shell can call the MPS MCP tools:

```bash
python3 bin/mcp-call.py --list                                   # available tools
python3 bin/mcp-call.py mps_mcp_list_open_projects '{}'
python3 bin/mcp-call.py mps_mcp_print_node '{"nodeReference":"r:...","format":"PLAIN TEXT"}' --project /path/to/project
python3 bin/mcp-call.py <tool> --args-file args.json --project /path/to/project
```

**Endpoint discovery** (the port is IDE-bound and changes per MPS restart): `--url` >
`~/.pi/agent/mcp.json` (`mcpServers.mps.url`) > `ss -tlnp | grep -i mps` (the MPS listening port) >
default `http://127.0.0.1:64342/stream`. The bridge speaks MCP Streamable HTTP (initialize →
notifications/initialized → tools/call, with the `mcp-session-id` header).

## Multiple corpora & web servers

Each corpus (`cache/<project>/export`) is independent. **A `corpus-web.py` instance serves ONE
corpus.** With several corpora:

- Check which corpus a running server serves: `curl -s http://localhost:8765/api/stats` → `corpusDir`.
- If it matches yours, just open the URL (it reads `review.json` live). If it serves a **different**
  corpus (or none runs), start one for your corpus on a free port:
  `python3 bin/corpus-web.py --corpus cache/<project>/export --port 8766`.
- A occupied port prints a helpful message (not a traceback) suggesting the check + a free port.
- The CLI tools need `--corpus` when several corpora exist (auto-detect exits otherwise).
- Keep verification scratch (args JSON, logs) **outside** the corpus dir (e.g. `cache/<project>/work/`);
  the scan is manifest-driven so stray files in the corpus do not pollute a re-scan, but a separate
  scratch dir is cleaner.

## Analysis on the AST

- **The find-usages index does NOT index statement-level concepts:** `FIND_INSTANCES`/`#instances`
  on `CatchClause`/`TryCatchStatement` → count 0, although they exist. Expression concepts
  (`EqualsExpression`/`IfStatement`) are indexed. Broad structural scans → the corpus (this toolkit)
  or `#nodes.ofConcept<C>()` iteration.
- **Generator artifacts are not model code:** `if(true)` in IntentionsDescriptor/EditorAspectDescriptor
  and the concept-switch do not exist as AST nodes → absent from the corpus. No false positives.
- **Enum `==` is canonical identity:** MPS generates `getEnum(x) == getEnum(y)` /
  `== SEnumOperations.getMember(…)`; enum members are canonical instances → **correct, not a bug**.
  String `==` regex hits are usually null guards, `"=="` as content, or log banners.
- **BL language UUID:** `f3061a53-9226-4cc5-a443-f952ceaf5816`.
- **Dir ≠ module name (worked example: ALEF, open source):** `languages/validatie/` = testspraak;
  `languages/objecten/` = gegevensspraak; `alef.runtime` = a Jackson stub solution (not ALEF code).

## MPS installation

- Find the MPS installation via `ps aux | grep mps` or the install dir (it may contain a space —
  that is the *installation*, not an open project; the IJPL-236112 MCP bug concerns open *project*
  paths with spaces). The render API lives in `plugins/mcp-tools/lib/mcp-tools.jar` under the
  installation (`JetBrainsMPSNodeMcpToolset`, `showNodeAppearance` →
  `HeadlessEditorComponent.getRootCell().renderText().getText()`).
