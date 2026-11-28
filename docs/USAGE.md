# Usage — voorbeelden

## Corpus genereren

Zie `LOAD-PROMPT.md` en `mps/export-via-mcp.md` (harness-onafhankelijk MCP-recept). Kern: pas
`mps/export.java` aan en insert+run via MCP (drie calls).

Configureerbare constanten bovenaan `export.java`:

| Constante | Betekenis | Default |
|---|---|---|
| `OUT_DIR` | uitvoermap (per project) | `…/cache/export` |
| `SCOPE_MODULES` | modules; `{}` = alle | `{"regelspraak","gegevensspraak"}` |
| `ASPECTS` | aspect-suffixen | behavior, typesystem, constraints, structure, generator, intentions, actions, plugin, translator |

- **Full project:** `SCOPE_MODULES = {}` (alle modules). Let op: rendert duizenden roots op de EDT;
  kan de MPS-UI even bezighouden. Begin eventueel met een subset.
- **Alleen behavior:** `ASPECTS = {"behavior"}`.
- **Aspect-modellen** heten `<taal>.<aspect>` (bv. `regelspraak.typesystem`); generator-modellen
  `…templates@generator`. De filter dekt beide.

Na afloop: `EXPORT_DONE files=N errors=M out=…` in `idea.log` (grep `EXPORT_`).

## Zoeken (offline)

```bash
cd <TOOLKIT_DIR>   # de map waar de toolkit staat (waar LOAD-PROMPT.md ligt)

# overzicht van de corpus
python3 bin/corpus-grep.py --list

# regex met node-ref-koppeling
python3 bin/corpus-grep.py "filterCurrent"
python3 bin/corpus-grep.py "getEnum.*==" --module regelspraak
python3 bin/corpus-grep.py "catch" --files

# letterlijk, hoofdletterongevoelig
python3 bin/corpus-grep.py "TODO" --literal -i

# node-ref van een bestand
python3 bin/corpus-grep.py --ref regelspraak/regelspraak.behavior/AantalQuantificatie_Behavior.txt

# andere corpus (ander project)
python3 bin/corpus-grep.py "pattern" --corpus cache/<project>/export
```

Of gewoon:
```bash
grep -rn "filterCurrent" cache/export/
rg "getEnum" cache/export/ -l
```

## Van treffer naar model

Elke treffer toont `└─ r:<model>(<naam>)/<id>  [Concept]`. Gebruik die node-ref:
```
mps_mcp_print_node(nodeReference=<ref>, format="JSON" of "PLAIN TEXT")
mps_mcp_query_nodes(operation="GET_TYPE", parameters={"nodeReference": <operand-ref>})
mps_mcp_check_root_node_problems(nodeReference=<ref>)
```
Bewerken: `mps_mcp_update_node` / `alter_nodes` — **nooit** de `.mps`-XML of de corpus-bestanden
(die zijn read-only projecties; regenereren overschrijft ze).

## Review-patronen (bewezen in ALEF)

```bash
# reference-equality op objecten (let op: enum-== is canoniek, geen bug — zie GOTCHAS)
python3 bin/corpus-grep.py "== " --module regelspraak
# lege/swallow catches
python3 bin/corpus-grep.py "catch" --files
# deling door variabele noemer
python3 bin/corpus-grep.py "/ [a-z]" 
# TODO/FIXME
python3 bin/corpus-grep.py "TODO|FIXME"
```

## Versheid

De corpus is een momentopname. Regenereer na modelwijzigingen of MAKE. `source_gen` (gegenereerde
Java) is een alternatief lees-oppervlak voor BL-code; de corpus dekt ook de declaratieve aspecten.
