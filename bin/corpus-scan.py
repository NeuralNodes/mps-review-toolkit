#!/usr/bin/env python3
"""corpus-scan — scan the MPS review corpus for logic patterns, emit findings.json.

Produces a structured findings file consumed by the web interface (Findings tab) and
usable for reporting. Each finding links back to a node reference via manifest.json.

Usage:
  python3 bin/corpus-scan.py                          # auto-detect corpus, write findings.json beside it
  python3 bin/corpus-scan.py --corpus cache/<project>/export --out findings.json

Patterns: empty/swallow/stacktrace-only/broad catches, TODO/FIXME, constant ifs,
debug output (System.out/err, printStackTrace), hardcoded colors. Dependency-free.
"""
import argparse
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_ROOT = os.path.normpath(os.path.join(HERE, "..", "cache"))

# default severity per pattern (P1 correctness / P2 defect / P3 maintainability)
SEVERITY = {
    "TODO_FIXME": "P2",
    "EMPTY_CATCH": "P3",
    "SWALLOW_RETURN_CATCH": "P3",
    "STACKTRACE_ONLY_CATCH": "P3",
    "BROAD_CATCH": "P3",
    "PRINT_STACKTRACE": "P3",
    "SYSOUT": "P3",
    "HARDCODED_COLOR": "P3",
    "CONST_IF": "P3",
}
LABEL = {
    "TODO_FIXME": "TODO / FIXME",
    "EMPTY_CATCH": "Empty catch",
    "SWALLOW_RETURN_CATCH": "Swallowing catch (return only)",
    "STACKTRACE_ONLY_CATCH": "Stacktrace-only catch",
    "BROAD_CATCH": "Broad catch (Exception/Throwable)",
    "PRINT_STACKTRACE": "printStackTrace()",
    "SYSOUT": "Debug print (System.out/err)",
    "HARDCODED_COLOR": "Hardcoded color",
    "CONST_IF": "Constant if condition",
}


def resolve_default_corpus():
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


def scan(corpus):
    manifest = {e["file"]: e for e in json.load(open(os.path.join(corpus, "manifest.json"), encoding="utf-8"))}
    findings = []

    def add(rel, ln, pattern, detail, snippet, hint=None):
        e = manifest.get(rel, {})
        findings.append({
            "id": len(findings) + 1,
            "pattern": pattern,
            "label": LABEL.get(pattern, pattern),
            "severity": SEVERITY.get(pattern, "P3"),
            "file": rel, "line": ln,
            "detail": detail, "snippet": snippet.strip()[:200],
            "module": e.get("module", "?"), "model": e.get("model", "?"),
            "concept": e.get("concept", "?"), "ref": e.get("ref", ""),
            "hint": hint,
        })

    for rel in manifest:
        p = os.path.join(corpus, rel)
        try:
            lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            continue
        file_text = "\n".join(lines)
        is_js = "<script" in file_text
        for i, line in enumerate(lines):
            s = line.strip()
            m = re.search(r'\b(TODO|FIXME|XXX|HACK)\b', s)
            if m:
                add(rel, i + 1, "TODO_FIXME", m.group(1), s)
            if re.search(r'if\s*\(\s*(true|false)\s*\)', s):
                add(rel, i + 1, "CONST_IF", s[:40], s)
            if 'printStackTrace()' in s:
                add(rel, i + 1, "PRINT_STACKTRACE", "", s)
            if re.search(r'System\.(out|err)\.print', s):
                add(rel, i + 1, "SYSOUT", "", s)
            if 'new Color(' in s or 'new  Color(' in s:
                add(rel, i + 1, "HARDCODED_COLOR", "", s)
            cm = re.search(r'catch\s*\(\s*([A-Za-z0-9_.]+)', s)
            if cm:
                etype = cm.group(1).split(".")[-1]
                indent = len(line) - len(line.lstrip())
                body = []
                for j in range(i + 1, len(lines)):
                    lj = lines[j]
                    if lj.strip() == "}" and (len(lj) - len(lj.lstrip())) <= indent:
                        break
                    if lj.strip():
                        body.append(lj.strip())
                noncomment = [b for b in body if not b.startswith("//") and b.strip() not in ("<no statements>", "<...>")]
                commented = any(b.startswith("//") for b in body)
                # heuristic hints to flag likely false positives
                hint = None
                if is_js:
                    hint = "JavaScript context (not Java)"
                elif commented:
                    hint = "commented catch — possibly intentional"
                elif "is valid" in "\n".join(lines[max(0, i - 6):i]) and any(re.match(r'return\s+false', b) for b in noncomment):
                    hint = "property-validator pattern (catch → false is the validation)"
                if etype in ("Exception", "Throwable", "RuntimeException"):
                    add(rel, i + 1, "BROAD_CATCH", etype, s, hint)
                if not noncomment:
                    add(rel, i + 1, "EMPTY_CATCH", etype, s, hint)
                elif all(re.match(r'return\b', b) for b in noncomment):
                    add(rel, i + 1, "SWALLOW_RETURN_CATCH", etype, " | ".join(noncomment)[:80], hint)
                elif any('printStackTrace()' in b for b in noncomment) and len(noncomment) <= 1:
                    add(rel, i + 1, "STACKTRACE_ONLY_CATCH", etype, s, hint)
    return findings, len(manifest)


def main():
    ap = argparse.ArgumentParser(description="Scan the MPS review corpus for logic patterns.")
    ap.add_argument("--corpus", default=None, help="corpus dir (default: auto-detect under cache/)")
    ap.add_argument("--out", default=None, help="output findings.json (default: <corpus>/findings.json)")
    args = ap.parse_args()
    corpus = os.path.abspath(args.corpus or resolve_default_corpus())
    if not os.path.isfile(os.path.join(corpus, "manifest.json")):
        sys.exit(f"No manifest.json in {corpus}; generate the corpus first (mps/export.java).")
    findings, nroots = scan(corpus)
    out = args.out or os.path.join(corpus, "findings.json")
    by = collections.Counter(f["pattern"] for f in findings)
    doc = {"corpusDir": corpus, "roots": nroots, "total": len(findings),
           "byPattern": dict(by), "findings": findings}
    json.dump(doc, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"Scanned {nroots} roots → {len(findings)} findings → {out}")
    for p, c in by.most_common():
        print(f"  {c:4d}  {p}")


if __name__ == "__main__":
    main()
