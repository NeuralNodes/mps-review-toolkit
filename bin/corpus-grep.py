#!/usr/bin/env python3
"""corpus-grep — search the MPS review corpus like ordinary source code.

The corpus (cache/<project>/export/) holds the PLAIN TEXT projection of MPS roots, generated
by mps/export.java (a console script that runs inside MPS). This script greps it and links hits back to
node references via manifest.json (to jump into MCP precisely).

Usage:
  corpus-grep.py PATTERN                 # regex over all files, with node ref
  corpus-grep.py PATTERN --files         # file names only
  corpus-grep.py PATTERN --module somelanguage --concept ConceptBehavior
  corpus-grep.py PATTERN --literal       # literal string instead of regex
  corpus-grep.py --list                  # show modules/models/aspects in the corpus
  corpus-grep.py --ref FILE              # show the node ref(s) of a file

Works offline (no MCP needed); only the corpus files + manifest.json.
"""
import argparse, json, os, re, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_ROOT = os.path.normpath(os.path.join(HERE, "..", "cache"))


def resolve_default_corpus():
    """Find the corpus without a hardcoded path: cache/export, or cache/<project>/export."""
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
        sys.exit("Multiple corpora found; choose with --corpus:\n  " + "\n  ".join(candidates))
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
    ap = argparse.ArgumentParser(description="Grep the MPS review corpus with node-ref linkage.")
    ap.add_argument("pattern", nargs="?", help="search pattern (regex, or --literal)")
    ap.add_argument("--corpus", default=None, help="corpus dir (default: auto-detect under cache/)")
    ap.add_argument("--files", action="store_true", help="show file names only")
    ap.add_argument("--literal", action="store_true", help="literal match instead of regex")
    ap.add_argument("--module", help="filter by module")
    ap.add_argument("--model", help="filter by model")
    ap.add_argument("--concept", help="filter by concept")
    ap.add_argument("--list", action="store_true", help="show corpus contents (modules/models)")
    ap.add_argument("--ref", metavar="FILE", help="show node ref(s) of a relative file")
    ap.add_argument("-i", "--ignore-case", action="store_true")
    ap.add_argument("--max", type=int, default=200, help="max hits (default 200)")
    args = ap.parse_args()

    corpus = os.path.abspath(args.corpus or resolve_default_corpus())
    if not os.path.isdir(corpus):
        sys.exit(f"Corpus not found: {corpus}\nGenerate it first via mps/export.java (see LOAD-PROMPT.md).")
    manifest = load_manifest(corpus)

    if args.list:
        per = collections.Counter()
        for rel in manifest:
            parts = rel.split("/")
            if len(parts) >= 2:
                per[(parts[0], parts[1])] += 1
        for (mod, model), c in sorted(per.items()):
            print(f"{c:5d}  {mod}/{model}")
        print(f"\nTotal: {len(manifest)} roots in {len(per)} models.")
        return

    if args.ref:
        e = manifest.get(args.ref)
        if not e:
            sys.exit(f"Not in manifest: {args.ref}")
        print(json.dumps(e, indent=2, ensure_ascii=False))
        return

    if not args.pattern:
        ap.error("pattern required (or --list / --ref)")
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
                        print(f"\n… truncated at {args.max} hits (--max).")
                        return
        if file_hit:
            matched_files.add(rel)
            if args.files:
                print(rel)
    if not args.files:
        print(f"\n{hits} hits in {len(matched_files)} files.")


if __name__ == "__main__":
    main()
