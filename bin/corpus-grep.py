#!/usr/bin/env python3
"""corpus-grep — doorzoek de MPS-review-corpus als gewone source code.

De corpus (cache/export/) bevat de PLAIN TEXT-projectie van MPS-roots, gegenereerd
door mps/export.java (optie B, draait in MPS). Dit script grept erdoorheen en koppelt
treffers via manifest.json terug aan node-references (om gericht in MCP te duiken).

Gebruik:
  corpus-grep.py PATTERN                 # regex over alle bestanden, met node-ref
  corpus-grep.py PATTERN --files         # alleen bestandsnamen
  corpus-grep.py PATTERN --module regelspraak --concept ConceptBehavior
  corpus-grep.py PATTERN --literal       # letterlijke string i.p.v. regex
  corpus-grep.py --list                  # toon modules/modellen/aspecten in de corpus
  corpus-grep.py --ref FILE              # toon de node-ref(s) van een bestand

Werkt offline (geen MCP nodig); alleen de corpus-bestanden + manifest.json.
"""
import argparse, json, os, re, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_ROOT = os.path.normpath(os.path.join(HERE, "..", "cache"))


def resolve_default_corpus():
    """Vind de corpus zonder hardcoded pad: cache/export, of cache/<project>/export."""
    direct = os.path.join(CACHE_ROOT, "export")
    if os.path.isdir(direct):
        return direct
    candidates = []
    if os.path.isdir(CACHE_ROOT):
        for name in sorted(os.listdir(CACHE_ROOT)):
            cand = os.path.join(CACHE_ROOT, name, "export")
            if os.path.isdir(cand):
                candidates.append(cand)
    if len(candidates) == 1:
        return candidates[0]
    if len(candidates) > 1:
        sys.exit("Meerdere corpora gevonden; kies met --corpus:\n  " + "\n  ".join(candidates))
    return direct


def load_manifest(corpus):
    mf = os.path.join(corpus, "manifest.json")
    if not os.path.exists(mf):
        return {}
    by_file = {}
    for e in json.load(open(mf)):
        by_file[e["file"]] = e
    return by_file


def iter_txt(corpus):
    for root, _, files in os.walk(corpus):
        for f in files:
            if f.endswith(".txt"):
                yield os.path.join(root, f)


def main():
    ap = argparse.ArgumentParser(description="Grep de MPS-review-corpus met node-ref-koppeling.")
    ap.add_argument("pattern", nargs="?", help="zoekpatroon (regex, of --literal)")
    ap.add_argument("--corpus", default=None, help="corpus-map (default: auto-detectie onder cache/)")
    ap.add_argument("--files", action="store_true", help="toon alleen bestandsnamen")
    ap.add_argument("--literal", action="store_true", help="letterlijke match i.p.v. regex")
    ap.add_argument("--module", help="filter op module")
    ap.add_argument("--model", help="filter op model")
    ap.add_argument("--concept", help="filter op concept")
    ap.add_argument("--list", action="store_true", help="toon corpus-inhoud (modules/modellen)")
    ap.add_argument("--ref", metavar="FILE", help="toon node-ref(s) van een relatief bestand")
    ap.add_argument("-i", "--ignore-case", action="store_true")
    ap.add_argument("--max", type=int, default=200, help="max treffers (default 200)")
    args = ap.parse_args()

    corpus = os.path.abspath(args.corpus or resolve_default_corpus())
    if not os.path.isdir(corpus):
        sys.exit(f"Corpus niet gevonden: {corpus}\nGenereer eerst via mps/export.java (zie LOAD-PROMPT.md).")
    manifest = load_manifest(corpus)

    if args.list:
        per = collections.Counter()
        for rel in manifest:
            parts = rel.split("/")
            if len(parts) >= 2:
                per[(parts[0], parts[1])] += 1
        for (mod, model), c in sorted(per.items()):
            print(f"{c:5d}  {mod}/{model}")
        print(f"\nTotaal: {len(manifest)} roots in {len(per)} modellen.")
        return

    if args.ref:
        e = manifest.get(args.ref)
        if not e:
            sys.exit(f"Niet in manifest: {args.ref}")
        print(json.dumps(e, indent=2, ensure_ascii=False))
        return

    if not args.pattern:
        ap.error("pattern verplicht (of --list / --ref)")
    flags = re.IGNORECASE if args.ignore_case else 0
    pat = re.compile(re.escape(args.pattern) if args.literal else args.pattern, flags)

    hits = 0
    matched_files = set()
    for path in iter_txt(corpus):
        rel = os.path.relpath(path, corpus)
        e = manifest.get(rel, {})
        if args.module and e.get("module") != args.module:
            continue
        if args.model and e.get("model") != args.model:
            continue
        if args.concept and e.get("concept") != args.concept:
            continue
        try:
            lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            continue
        file_hit = False
        for ln, line in enumerate(lines, 1):
            if pat.search(line):
                file_hit = True
                if not args.files:
                    ref = e.get("ref", "?")
                    print(f"{rel}:{ln}: {line.strip()[:160]}")
                    print(f"    └─ {ref}  [{e.get('concept','?')}]")
                    hits += 1
                    if hits >= args.max:
                        print(f"\n… afgekapt op {args.max} treffers (--max).")
                        return
        if file_hit:
            matched_files.add(rel)
            if args.files:
                print(rel)
    if not args.files:
        print(f"\n{hits} treffers in {len(matched_files)} bestanden.")


if __name__ == "__main__":
    main()
