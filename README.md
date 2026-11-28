# MPS Review Toolkit

Grep-bare toegang tot JetBrains MPS-modellen voor code-review en analyse — **branch- en project-onafhankelijk**.

## Het probleem

MPS-modellen zijn opaque XML (`.mps`); je kunt er niet doorheen grep'en als door source code.
Elke inspectie via de MCP-tools kost een round-trip (en de find-usages-index indexeert statement-level
concepten niet). Dat maakt breed ontdekken en logica lezen traag en frictievol.

## De oplossing

Een **tekst-spiegel van de modellen**: een console-script draait *in MPS* (optie B), rendert elke root
naar zijn **PLAIN TEXT-editor-projectie** (via `HeadlessEditorComponent`), en schrijft die naar een
grep-bare corpus op schijf. Daarna zoek/lees je offline als over gewone source code, met node-references
om gericht in MCP te duiken.

```
MPS (IDE, draait al)  ──renderText().getText()──►  cache/export/<module>/<model>/<root>.txt
   ▲                                                   │
   │ MCP (insert + run console-script)                 │ grep / read (offline)
   │                                                   ▼
agent/harness (MCP)  ◄──────────────────────────  bin/corpus-grep.py  (treffer → node-ref)
```

## Structuur

```
mps-review-toolkit/
├── README.md            dit bestand
├── LOAD-PROMPT.md       ★ plak dit in een harness om de toolkit te laden (elk project/branch)
├── bin/
│   └── corpus-grep.py   grep over de corpus + node-ref-koppeling (offline, geen MCP)
├── mps/
│   ├── export.java      het console-export-script (optie B; configureerbaar)
│   └── export-via-mcp.md harness-onafhankelijk MCP-recept (insert + run + verifieer)
├── docs/
│   ├── ARCHITECTURE.md  hoe het werkt, waar het draait
│   ├── USAGE.md         gebruik + voorbeelden
│   └── GOTCHAS.md       de ontdekte MCP/API-kuilen (lees dit!)
└── cache/
    └── export/          de corpus (gegenereerd, niet committen)
```

## Quickstart

1. **Lees `LOAD-PROMPT.md`** en plak die in je harness (elke agent met MPS-MCP).
2. De agent genereert de corpus voor het open project (via `mps/export.java` + MCP).
3. Zoek offline:
   ```bash
   python3 bin/corpus-grep.py "filterCurrent"
   python3 bin/corpus-grep.py "getEnum.*==" --module regelspraak
   python3 bin/corpus-grep.py --list
   grep -rn "catch" cache/export/
   ```
4. Elke treffer toont de **node-reference** → gebruik die voor MCP-verificatie/edit.

## Waarom optie B (in MPS) en niet de XML parsen?

- De `.mps`-XML gebruikt opaque IDs; semantisch lezen kan niet, bewerken corrupt modellen.
- `HeadlessEditorComponent.getRootCell().renderText().getText()` geeft de **echte editor-notatie**,
  trouw aan het model, voor élk aspect (behavior, typesystem, constraints, structure, generator, …).
- Eén console-trigger rendert alles in-process (snel, geen per-knoop HTTP).

## Grenzen

- **Read-only spiegel** voor analyse; bewerken blijft via MCP (het model is de bron van waarheid).
- Momentopname: regenereer na modelwijzigingen/MAKE.
- Dekking = de gekozen `ASPECTS`/`SCOPE_MODULES` (default: code-bearing aspecten).
- Voor BL-Java is `source_gen` ook leesbaar; de corpus vult vooral de declaratieve aspecten aan.

Zie `docs/USAGE.md` voor details en `docs/GOTCHAS.md` voor de valkuilen.
