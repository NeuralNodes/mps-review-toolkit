# Export via MCP — harness-onafhankelijk recept

De corpus genereer je met **drie MCP-calls**. Dit werkt in élke harness die de MPS-MCP-server
aanspreekt (pi, Claude Code, Cursor, een eigen MCP-client, …). Alleen de tool-naam-prefix
verschilt per client; de stabiele suffix is `mps_mcp_*`.

| Harness | Tool-naam voorbeeld |
|---|---|
| pi | `mcp__mps__mps_mcp_parse_java_and_insert` |
| Claude Code / generiek | `mcp__mps__mps_mcp_parse_java_and_insert` (of de door de client gekozen prefix) |

Match op de **stabiele suffix** `mps_mcp_*`, niet op de prefix.

## Vereisten

- MPS draait met het doelproject open; de MCP-server is verbonden.
- `projectPath` = de `mpsProjectBaseDirectory` uit `mps_mcp_list_open_projects` (op élke call).
- Geen project-specifieke imports nodig: `export.java` haalt de repository generiek op via
  `ProjectHelper.getProjectRepository(ProjectManager…getOpenProjects()[0])`.

## De drie calls

### 1. Insert het export-script als console-commando

Tool: `mps_mcp_parse_java_and_insert`
```json
{
  "projectPath": "<PROJECT_PAD>",
  "parameters": {
    "code": "<inhoud van mps/export.java>",
    "featureKind": "STATEMENTS",
    "insert": { "mode": "console" }
  }
}
```
- `parameters` is volgens het MCP-schema een **JSON-string** (serialiseer het object).
- `featureKind: STATEMENTS` → verpakt als `BLCommand`; `insert.mode: console` → vervangt de console-input.
- **Geen `import`/`package`** in de code; fully-qualified namen (zie GOTCHAS).
- Succes: `ok: true`, geen `warnings` over unresolved names.

### 2. Run het console-commando

Tool: `mps_mcp_run_console_command`
```json
{ "projectPath": "<PROJECT_PAD>" }
```
- Voert async uit (rendert alle roots in-process, schrijft de corpus).
- Antwoord bevat `executed: true`; het resultaat lees je in stap 3.

### 3. Verifieer

Tool: `mps_mcp_read_ide_log`
```json
{ "projectPath": "<PROJECT_PAD>", "sinceMinutes": 3, "minLevel": "INFO", "grep": "EXPORT_" }
```
- Verwacht: `EXPORT_DONE files=N errors=M out=…`.
- Bij compilefouten: `minLevel: "WARN"` toont SEVERE-regels met de gegenereerde `Main.java`-regelnummers.

## Configureer export.java per run

Pas de constanten bovenaan aan:
- `OUT_DIR` → `…/cache/<projectnaam>/export`
- `SCOPE_MODULES` → `{}` (alle modules) of een subset
- `ASPECTS` → gewenste aspecten

## Zonder harness / MCP (handmatig)

`export.java` is geldige console-Java (FQN, geen imports). Een gebruiker kan de inhoud in de
**MPS Console** (Tools ▸ Console) plaatsen en met Ctrl+Enter uitvoeren — geen MCP nodig.
De projectional editor accepteert grote Java-blokken niet altijd via plakken; de MCP-route
(stap 1) is de betrouwbare insert-manier. Daarna is de corpus gewoon grep-baar.

## pi-codemode (optioneel voorbeeld)

In pi kun je bovenstaande in één codemode-script doen (`tools["mcp__mps__mps_mcp_…"]({…})`).
Dat is een gemak, geen vereiste — elk MCP-client kan de drie calls doen.
