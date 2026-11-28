# Load-prompt — MPS Review Toolkit (harness- én locatie-onafhankelijk)

Plak onderstaande in een willekeurige agent/harness met MPS-MCP (pi, Claude Code, Cursor, …).
De toolkit kan overal staan (gekloond, gedeeld, andere machine). **`TOOLKIT_DIR` = de absolute
map waar dit `LOAD-PROMPT.md` staat** — de agent leidt die af uit de locatie van dit bestand
(en vervangt `<TOOLKIT_DIR>` overal door die map). Geen hardcoded paden.

---

```
TOOLKIT_DIR = de absolute map van dit LOAD-PROMPT.md-bestand (de toolkit-root).
Lees <TOOLKIT_DIR>/README.md, <TOOLKIT_DIR>/docs/USAGE.md en <TOOLKIT_DIR>/docs/GOTCHAS.md.
Deze toolkit geeft je grep-bare toegang tot MPS-modellen via een PLAIN TEXT-corpus.

1. Verifieer de MPS-MCP-verbinding: mps_mcp_list_open_projects. Gebruik de
   mpsProjectBaseDirectory van het open project als projectPath op élke MCP-call;
   noem dit PROJECT_PAD en de projectnaam PROJECT_NAAM.
   (Geen project open? Vraag de gebruiker MPS te starten / het project te openen.)
   Tool-namen verschillen per harness; match op de stabiele suffix mps_mcp_*.

2. Genereer de corpus voor dit project (zie <TOOLKIT_DIR>/mps/export-via-mcp.md):
   a. Pas <TOOLKIT_DIR>/mps/export.java aan:
      - OUT_DIR = <TOOLKIT_DIR>/cache/<PROJECT_NAAM>/export   (absolute map)
      - SCOPE_MODULES = {} voor alle modules, of een subset
      - ASPECTS = de gewenste aspecten (default staat goed voor code-review)
   b. Drie MCP-calls:
      - mps_mcp_parse_java_and_insert: parameters={code:<inhoud export.java>,
        featureKind:"STATEMENTS", insert:{mode:"console"}}  (parameters als JSON-string;
        geen import/package in de code)
      - mps_mcp_run_console_command
      - mps_mcp_read_ide_log: grep "EXPORT_" → verwacht "EXPORT_DONE files=… errors=…"
   c. Controleer: python3 <TOOLKIT_DIR>/bin/corpus-grep.py --list

3. Analyseer offline over de corpus (geen MCP nodig):
   - python3 <TOOLKIT_DIR>/bin/corpus-grep.py PATTERN [--module X --concept Y --files --literal]
   - of gewone grep/rg over <TOOLKIT_DIR>/cache/<PROJECT_NAAM>/export/
   Elke treffer toont de node-reference (manifest.json) voor gerichte MCP-verificatie.

4. Voor diepe verificatie/bewerking: MCP op de node-refs — mps_mcp_print_node (PLAIN TEXT/JSON),
   mps_mcp_query_nodes GET_TYPE, mps_mcp_check_root_node_problems. Bewerken: alleen via MCP,
   nooit de .mps-XML of de corpus-bestanden (read-only projecties).

Belangrijkste gotchas (zie docs/GOTCHAS.md):
- renderText().getText()  (NIET toString() → object-hash)
- SModel.getModelName() retourneert String (niet SModelName); direct vergelijken
- console-Java: fully-qualified namen, GEEN import/package declarations
- repository generiek: ProjectHelper.getProjectRepository(ProjectManager…getOpenProjects()[0])
- de find-usages-index indexeert statement-level concepten (CatchClause/TryCatchStatement) NIET
- enum-== in MPS is canonieke identiteit (getEnum == getMember) → geen bug

Geef daarna een korte samenvatting van de corpus (modules/modellen/roots) en wacht op mijn opdracht.
```

---

## Snelle variant (corpus bestaat al)

```
TOOLKIT_DIR = de absolute map van dit LOAD-PROMPT.md-bestand.
Lees <TOOLKIT_DIR>/README.md en <TOOLKIT_DIR>/docs/GOTCHAS.md.
De MPS-review-corpus staat in <TOOLKIT_DIR>/cache/<PROJECT_NAAM>/export/ (kies de projectmap).
Gebruik <TOOLKIT_DIR>/bin/corpus-grep.py (of grep) om de modellen te doorzoeken; elke treffer
heeft een node-reference voor MCP-verificatie. Verifieer de MCP-verbinding
(mps_mcp_list_open_projects) en wacht op mijn opdracht.
```

## Notes

- De toolkit is **locatie-onafhankelijk**: kloon/plaats hem ergens, `TOOLKIT_DIR` volgt uit de locatie.
- **Harness-onafhankelijk**: elke agent met MPS-MCP; match op de `mps_mcp_*`-suffix.
- **Project-onafhankelijk**: `export.java` gebruikt geen project-specifieke classes; per project
  een eigen `cache/<PROJECT_NAAM>/export/`.
- `mps/export.java` is het enige dat je per run aanpast (OUT_DIR / SCOPE_MODULES / ASPECTS).
- Regenereer na modelwijzigingen of MAKE; de corpus is een momentopname.
- Zonder MCP: een gebruiker kan export.java in de MPS Console uitvoeren (zie export-via-mcp.md).
