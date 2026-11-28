# Gotchas — de ontdekte kuilen (lees dit voor je debugt)

## Render-API

- **`renderText().getText()`, NIET `toString()`.** `EditorCell.renderText()` retourneert een
  `TextBuilder`; `.toString()` geeft de object-hash (`TextBuilderImpl@1382c7a7`, 53 chars),
  `.getText()` geeft de echte tekst. Symptoom van de fout: corpus-bestanden van ~53 chars met
  `TextBuilderImpl@…`, grep vindt niets.
- **`HeadlessEditorComponent(SNode, SRepository)`** (lib/mps-editor.jar) is de headless renderer;
  `.getRootCell().renderText().getText()`. Draait op de EDT (console-context is EDT).
- `SNode.getPresentation()` geeft een zinvolle root-naam (bv. `AantalQuantificatie_Behavior`);
  `getName()` is vaak null voor ConceptBehavior-roots. Gebruik presentatie voor bestandsnamen.

## Console-Java via `parse_java_and_insert`

- **`featureKind: STATEMENTS` accepteert GEEN `import`/`package` declarations.** Gebruik
  fully-qualified namen; die resolven tegen de console-imports + module-deps.
- **Classes importeren in de console:** `mps_mcp_model_dependency(modelReference="console",
  targetModels=[…])` voor project-specifieke classes. Platform-classes (HeadlessEditorComponent,
  openapi, ProjectHelper, ProjectManager) resolven via de module-deps van de console — géén
  import nodig. De generieke repository-accessor heeft dus geen project-specifieke imports.
- **`SModel.getModelName()` retourneert `String`** (de modelnaam); `SModel.getName()` retourneert
  `SModelName`. Verwissel ze niet: `getModelName().getSimpleName()` → `UnknownInstanceMethodCall`
  → `<!TextGen not found!>` in de gegenereerde Java → compilefouten (`';' expected`,
  `unclosed character literal`). Vergelijk direct: `"regelspraak.behavior".equals(md.getModelName())`.
- **Model schoon ≠ gegenereerde Java compileert.** De checker kan 0 problemen melden terwijl de
  gegenereerde console-Java faalt (bv. door een UnknownInstanceMethodCall). Check `idea.log` op
  SEVERE compilefouten na het runnen.
- `insert.mode: console` vervangt de console-input; `run_console_command` voert async uit. Lees het
  resultaat via `get_console_history(includeResponses=true)` of `idea.log` (System.out → STDOUT).

## MCP-paramvormen

- `parameters` = een JSON-**string** (geen object) bij query_nodes/query_types/alter_nodes/parse_java.
- `conceptRefs` / `modules` / `names` / `targetModels` = string-of-array (JSON-array als string).
- `search_concepts` gebruikt **`searchTexts`** (niet `searchStrings`/`query`).
- `get_concept_details detail:"shape"` laat role-namen/sourceNodes weg; gebruik volledige detail.
- `check_root_node_problems`: `nodeReference` accepteert node-, model- én module-ref; `perRoot=true`
  geeft rijen per model/root met `messages` (severity/message/count/node).
- **Repository generiek:** `jetbrains.mps.ide.project.ProjectHelper.getProjectRepository(
  com.intellij.openapi.project.ProjectManager.getInstance().getOpenProjects()[0])`. In MPS
  standalone is het open project een IntelliJ `ProjectImpl` — `instanceof MPSProject` is **false**;
  gebruik `ProjectHelper` (niet een directe cast). `MPSProject` heeft géén `getInstance(Project)`.
- *(pi-specifiek, optioneel)* codemode `store()` heeft een **256 KB-limiet**; schrijf grote
  resultaten naar bestanden. codemode heeft **geen `setTimeout`/timers**; async afhandeling via
  opeenvolgende calls. Andere harnessen hebben deze beperkingen niet.

## Analyse op de AST

- **De find-usages-index indexeert statement-level concepten NIET:** `FIND_INSTANCES`/`#instances`
  op `CatchClause`/`TryCatchStatement` → count 0, terwijl ze bestaan. Expressie-concepten
  (`EqualsExpression`/`IfStatement`) wél. Brede structurele scans → de corpus (deze toolkit) of
  `#nodes.ofConcept<C>()`-iteratie.
- **Generator-artefacten zijn geen modelcode:** `if(true)` in IntentionsDescriptor/EditorAspectDescriptor
  en de concept-switch bestaan niet als AST-knoop → afwezig in de corpus. Geen valse positieven.
- **Enum-`==` is canonieke identiteit:** MPS genereert `getEnum(x) == getEnum(y)` /
  `== SEnumOperations.getMember(…)`; enum-leden zijn canonieke instanties → **correct, geen bug**.
  String-`==`-regex-treffers zijn meistal null-guards, `"=="`-als-inhoud, of log-banners.
- **BL-taal-UUID:** `f3061a53-9226-4cc5-a443-f952ceaf5816`.
- **Map ≠ modulenaam (ALEF):** `languages/validatie/` = testspraak; `languages/objecten/` = gegevensspraak;
  `alef.runtime` = Jackson-stub-oplossing (geen ALEF-code).

## MPS-installatie

- MPS-installatie: vindbaar via `ps aux | grep mps` of de installatie-map (voorbeeld op deze
  machine: `/home/friso/opt/MPS 2026.1/`, pad mét spatie — dat is de *installatie*, geen open
  project; de IJPL-236112 MCP-bug gaat over open *project*-paden met spaties). De render-API zit
  in `plugins/mcp-tools/lib/mcp-tools.jar` onder de installatie.
- Render-API ontdekt uit `plugins/mcp-tools/lib/mcp-tools.jar` (`JetBrainsMPSNodeMcpToolset`,
  `showNodeAppearance` → `HeadlessEditorComponent.getRootCell().renderText().getText()`).
