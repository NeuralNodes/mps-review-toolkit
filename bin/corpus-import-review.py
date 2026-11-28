#!/usr/bin/env python3
"""corpus-import-review — extract verified findings from a markdown review document.

Parses finding sections such as `### B1 — Title (P1)` or `**V4-1 — Title (P2).**` from a
review document (e.g. CODE_REVIEW_FULL.md) into structured curated findings, keeping the full
narrative description. These can be merged into review.json (source="review") so the verified
review — not just the raw pattern scan — is browsable in the web Findings tab.

Usage:
  python3 bin/corpus-import-review.py path/to/CODE_REVIEW_FULL.md --out curated.json
  python3 bin/corpus-import-review.py path/to/CODE_REVIEW_FULL.md --merge   # into review.json

Curated finding schema:
  { id, source:"review", title, severity, area, description, ref, location, status:"open" }
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_ROOT = os.path.normpath(os.path.join(HERE, "..", "cache"))

HEAD = re.compile(r'^###\s+([A-Za-z0-9][A-Za-z0-9-]*)\s+[—-]\s+(.*?)\s*\((P\d)[^)]*\)\s*$')
BOLD = re.compile(r'^\*\*([A-Za-z0-9][A-Za-z0-9-]*)\s+[—-]\s+(.*?)\s*\((P\d)[^)]*\)\.\*\*\s*(.*)$')
SECTION = re.compile(r'^##\s+\d+\.\s+(.*)$')
REF = re.compile(r'r:[0-9a-f-]+\([^)]*\)/\d+')


def resolve_default_corpus():
    direct = os.path.join(CACHE_ROOT, "export")
    if os.path.isdir(direct):
        return direct
    cands = []
    if os.path.isdir(CACHE_ROOT):
        for n in sorted(os.listdir(CACHE_ROOT)):
            c = os.path.join(CACHE_ROOT, n, "export")
            if os.path.isdir(c):
                cands.append(c)
    if len(cands) == 1:
        return cands[0]
    return direct


def area_for(section):
    s = section.lower()
    if "java runtime" in s and "minor" not in s:
        return "Java runtime"
    if "minor presentation" in s:
        return "Java runtime (minor)"
    if "merlin" in s:
        return "Merlin runtime"
    if "interpreter" in s:
        return "Interpreter"
    if "baselanguage" in s:
        return "BaseLanguage logic"
    if "mps model" in s or "checker" in s:
        return "MPS models"
    if "editor" in s or "color" in s:
        return "Editor / colors"
    return section or "Review"


def parse(md_text):
    lines = md_text.splitlines()
    findings = []
    area = "Review"
    cur = None

    def flush():
        nonlocal cur
        if cur:
            body = "\n".join(cur["body"]).strip()
            m = REF.search(body)
            cur["description"] = body
            cur["ref"] = m.group(0) if m else ""
            loc = re.search(r'\*\*File:\*\*\s*(.+)', body)
            cur["location"] = loc.group(1).strip() if loc else ""
            del cur["body"]
            findings.append(cur)
            cur = None

    for line in lines:
        sec = SECTION.match(line)
        if sec:
            flush()
            area = area_for(sec.group(1))
            continue
        h = HEAD.match(line)
        b = BOLD.match(line)
        if h or b:
            flush()
            if h:
                fid, title, sev = h.group(1), h.group(2), h.group(3)
                rest = ""
            else:
                fid, title, sev, rest = b.group(1), b.group(2), b.group(3), b.group(4)
            cur = {"id": fid, "source": "review", "title": title.strip(),
                   "severity": sev, "area": area, "status": "open",
                   "body": [rest] if rest else []}
            continue
        if line.startswith("## ") or line.startswith("### "):
            flush()
            continue
        if cur is not None:
            cur["body"].append(line)
    flush()
    return findings


def main():
    ap = argparse.ArgumentParser(description="Import verified findings from a markdown review doc.")
    ap.add_argument("doc", help="markdown review document (e.g. CODE_REVIEW_FULL.md)")
    ap.add_argument("--out", default=None, help="output curated.json (default: <corpus>/curated.json)")
    ap.add_argument("--corpus", default=None, help="corpus dir (for --merge / default out)")
    ap.add_argument("--merge", action="store_true", help="merge into review.json instead of a separate file")
    ap.add_argument("--status", choices=["open", "confirmed", "false-positive", "fixed", "wontfix"],
                    default=None, help="initial status for imported findings (default: open)")
    args = ap.parse_args()
    if not os.path.isfile(args.doc):
        sys.exit(f"Not found: {args.doc}")
    findings = parse(open(args.doc, encoding="utf-8").read())
    review_doc = os.path.basename(args.doc)
    stem = os.path.splitext(review_doc)[0]
    for f in findings:
        f["reviewDoc"] = review_doc
        if args.status:
            f["status"] = args.status
    corpus = os.path.abspath(args.corpus or resolve_default_corpus())
    if args.merge:
        sys.path.insert(0, HERE)
        import importlib.util
        spec = importlib.util.spec_from_file_location("cr", os.path.join(HERE, "corpus-review.py"))
        cr = importlib.util.module_from_spec(spec); spec.loader.exec_module(cr)
        doc = cr.get_doc(corpus)
        by_id = {}
        for f in doc["findings"]:
            by_id.setdefault(f["id"], f)
        added = 0
        tagged = 0
        for f in findings:
            fid = f["id"]
            ex = by_id.get(fid)
            if ex is not None:
                ex_doc = ex.get("reviewDoc")
                if ex_doc in (None, review_doc):
                    # same review: tag the existing finding, preserve its marks
                    if ex.get("reviewDoc") != review_doc:
                        ex["reviewDoc"] = review_doc
                        tagged += 1
                    continue
                # a different review with the same logical id: qualify the new id
                f["id"] = f"{stem}-{fid}"
            f.setdefault("key", f"review:{review_doc}:{fid}")
            f.setdefault("pattern", "REVIEW")
            f.setdefault("label", f["title"])
            f.setdefault("file", ""); f.setdefault("line", 0)
            f.setdefault("module", f["area"]); f.setdefault("model", ""); f.setdefault("concept", "")
            f.setdefault("snippet", f["title"]); f.setdefault("hint", None)
            f.setdefault("reviewSeverity", None); f.setdefault("note", "")
            f.setdefault("reviewedBy", None); f.setdefault("reviewedAt", None)
            doc["findings"].append(f)
            by_id[f["id"]] = f
            added += 1
        cr.save_review(corpus, doc)
        print(f"Merged {added} new + tagged {tagged} (reviewDoc={review_doc}) into {cr.review_path(corpus)} (total {len(doc['findings'])})")
    else:
        out = args.out or os.path.join(corpus, "curated.json")
        json.dump({"source": "review", "doc": os.path.abspath(args.doc),
                   "total": len(findings), "findings": findings},
                  open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"Extracted {len(findings)} curated findings → {out}")
    by_area = {}
    for f in findings:
        by_area[f["area"]] = by_area.get(f["area"], 0) + 1
    for a, c in sorted(by_area.items()):
        print(f"  {c:3d}  {a}")


if __name__ == "__main__":
    main()
