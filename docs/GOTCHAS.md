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
- *(pi-specific, optional)* codemode `store()` has a **256 KB limit**; write large results to files.
  codemode has **no `setTimeout`/timers**; handle async via successive calls. Other harnesses do not
  have these limitations.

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
