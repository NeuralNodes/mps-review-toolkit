#!/usr/bin/env python3
"""corpus-review — manage a review state over the corpus findings; harness-friendly.

The review state lives in `review.json` beside the corpus (cache/<project>/review.json).
It is the shared contract between the web interface and an agent/harness (pi, Claude Code, …):
both read and write the same file, so a user can mark findings in the browser and the agent can
read those decisions, or vice versa.

Schema (mps-review-toolkit/review@1):
  { schema, project, corpusDir, created, updated,
    findings: [ { id, pattern, label, severity, file, line, ref, module, model, concept,
                  snippet, hint, status, reviewSeverity, note, reviewedBy, reviewedAt } ] }
  status: open | confirmed | false-positive | fixed | wontfix

Usage:
  corpus-review.py init                          # create review.json from findings.json
  corpus-review.py list [--status S] [--severity S] [--module M] [--pattern P]
  corpus-review.py show F-001
  corpus-review.py mark F-001 confirmed --severity P1 --note "real bug" --by <name>
  corpus-review.py summary
  corpus-review.py export [--out report.md] [--format md|json]

Dependency-free (Python 3 stdlib). An agent can drive the whole review via these commands.
"""
import argparse
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_ROOT = os.path.normpath(os.path.join(HERE, "..", "cache"))
SCHEMA = "mps-review-toolkit/review@1"
STATUSES = ["open", "confirmed", "false-positive", "fixed", "wontfix"]


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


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
    if len(cands) > 1:
        sys.exit("Multiple corpora; choose with --corpus:\n  " + "\n  ".join(cands))
    return direct


def review_path(corpus):
    return os.path.join(corpus, "review.json")


def load_review(corpus):
    p = review_path(corpus)
    if os.path.isfile(p):
        return json.load(open(p, encoding="utf-8"))
    return None


def save_review(corpus, doc):
    doc["updated"] = now()
    json.dump(doc, open(review_path(corpus), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def init_review(corpus):
    fp = os.path.join(corpus, "findings.json")
    if not os.path.isfile(fp):
        sys.exit(f"No findings.json in {corpus}; run bin/corpus-scan.py first.")
    scan = json.load(open(fp, encoding="utf-8"))
    existing = load_review(corpus)
    old = {}
    if existing:
        old = {f.get("key"): f for f in existing.get("findings", []) if f.get("key")}
    findings = []
    for i, f in enumerate(scan.get("findings", []), 1):
        key = f"{f.get('file')}:{f.get('line')}:{f.get('pattern')}"
        prev = old.get(key, {})
        findings.append({
            "id": f"F-{i:03d}",
            "key": key,
            "source": "scan",
            "pattern": f.get("pattern"), "label": f.get("label"),
            "severity": f.get("severity", "P3"),
            "file": f.get("file"), "line": f.get("line"), "ref": f.get("ref", ""),
            "module": f.get("module"), "model": f.get("model"), "concept": f.get("concept"),
            "snippet": f.get("snippet", ""), "hint": f.get("hint"),
            "status": prev.get("status", "open"),
            "reviewSeverity": prev.get("reviewSeverity"),
            "note": prev.get("note", ""),
            "reviewedBy": prev.get("reviewedBy"),
            "reviewedAt": prev.get("reviewedAt"),
        })
    # Preserve imported review findings (source == "review") across re-init; they are not in the scan.
    scan_keys = {f["key"] for f in findings}
    if existing:
        for f in existing.get("findings", []):
            if f.get("source") == "review" and f.get("key") not in scan_keys:
                findings.append(f)
    doc = {
        "schema": SCHEMA,
        "project": os.path.basename(os.path.dirname(corpus)),
        "corpusDir": corpus,
        "created": existing.get("created") if existing else now(),
        "updated": now(),
        "findings": findings,
    }
    save_review(corpus, doc)
    return doc


def get_doc(corpus):
    doc = load_review(corpus)
    if doc is None:
        doc = init_review(corpus)
    return doc


def eff_severity(f):
    return f.get("reviewSeverity") or f.get("severity")


def cmd_init(args):
    doc = init_review(args.corpus)
    print(f"review.json initialised: {len(doc['findings'])} findings → {review_path(args.corpus)}")


def cmd_list(args):
    doc = get_doc(args.corpus)
    rows = doc["findings"]
    if args.status:
        rows = [f for f in rows if f["status"] == args.status]
    if args.severity:
        rows = [f for f in rows if eff_severity(f) == args.severity]
    if args.module:
        rows = [f for f in rows if f["module"] == args.module]
    if args.pattern:
        rows = [f for f in rows if f["pattern"] == args.pattern]
    for f in rows:
        hint = f"  [hint: {f['hint']}]" if f.get("hint") else ""
        note = f"  note: {f['note']}" if f.get("note") else ""
        print(f"{f['id']}  {eff_severity(f)}  {f['status']:14s}  {f['label']:32s}  {f['file']}:{f['line']}{hint}{note}")
    print(f"\n{len(rows)} findings shown.")


def cmd_show(args):
    doc = get_doc(args.corpus)
    f = next((x for x in doc["findings"] if x["id"] == args.id), None)
    if not f:
        sys.exit(f"No finding {args.id}")
    print(json.dumps(f, ensure_ascii=False, indent=2))


def cmd_mark(args):
    if args.status not in STATUSES:
        sys.exit(f"status must be one of {STATUSES}")
    doc = get_doc(args.corpus)
    f = next((x for x in doc["findings"] if x["id"] == args.id), None)
    if not f:
        sys.exit(f"No finding {args.id}")
    f["status"] = args.status
    if args.severity:
        f["reviewSeverity"] = args.severity
    if args.note is not None:
        f["note"] = args.note
    f["reviewedBy"] = args.by or "agent"
    f["reviewedAt"] = now()
    save_review(args.corpus, doc)
    print(f"{args.id} → {args.status}" + (f" ({args.severity})" if args.severity else ""))


def cmd_summary(args):
    doc = get_doc(args.corpus)
    fs = doc["findings"]
    by_status = {}
    by_sev = {}
    for f in fs:
        by_status[f["status"]] = by_status.get(f["status"], 0) + 1
        s = eff_severity(f)
        by_sev[s] = by_sev.get(s, 0) + 1
    print(f"Total: {len(fs)} findings")
    print("By status:", ", ".join(f"{k}={v}" for k, v in sorted(by_status.items())))
    print("By severity:", ", ".join(f"{k}={v}" for k, v in sorted(by_sev.items())))
    open_conf = [f for f in fs if f["status"] in ("open", "confirmed")]
    print(f"Needs attention (open+confirmed): {len(open_conf)}")


def export_md(doc):
    fs = doc["findings"]
    lines = [f"# Review report — {doc.get('project','')}", "",
             f"Generated: {now()} · Schema: {doc.get('schema')}", "",
             f"Total findings: {len(fs)}", ""]
    by_status = {}
    for f in fs:
        by_status.setdefault(f["status"], []).append(f)
    order = ["confirmed", "open", "fixed", "wontfix", "false-positive"]
    for st in order:
        rows = by_status.get(st, [])
        if not rows:
            continue
        lines.append(f"## {st} ({len(rows)})")
        lines.append("")
        for f in sorted(rows, key=lambda x: (eff_severity(x), x.get("module") or "")):
            is_review = f.get("source") == "review"
            title = f.get("title") or f.get("label") or f["id"]
            lines.append(f"### {f['id']} · {eff_severity(f)} · {title}")
            if is_review:
                if f.get("location"):
                    lines.append(f"- **Location:** {f['location']}")
                if f.get("area"):
                    lines.append(f"- **Area:** {f['area']}")
            else:
                lines.append(f"- **Location:** `{f.get('file','')}:{f.get('line','')}` ({f.get('module','')} / {f.get('concept','')})")
            if f.get("ref"):
                lines.append(f"- **Node:** `{f['ref']}`")
            if is_review and f.get("description"):
                lines.append("")
                lines.append(f["description"])
                lines.append("")
            elif f.get("snippet"):
                lines.append(f"- **Snippet:** `{f['snippet']}`")
            if f.get("hint"):
                lines.append(f"- **Scan hint:** {f['hint']}")
            if f.get("note"):
                lines.append(f"- **Note:** {f['note']}")
            if f.get("reviewedBy"):
                lines.append(f"- **Reviewed by:** {f['reviewedBy']} at {f.get('reviewedAt')}")
            lines.append("")
    return "\n".join(lines)


def cmd_export(args):
    doc = get_doc(args.corpus)
    if args.format == "json":
        out = json.dumps(doc, ensure_ascii=False, indent=1)
    else:
        out = export_md(doc)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(out)
        print(f"Exported → {args.out}")
    else:
        print(out)


def main():
    ap = argparse.ArgumentParser(description="Manage the MPS review state (harness-friendly).")
    ap.add_argument("--corpus", default=None, help="corpus dir (default: auto-detect under cache/)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    pl = sub.add_parser("list")
    pl.add_argument("--status"); pl.add_argument("--severity"); pl.add_argument("--module"); pl.add_argument("--pattern")
    ps = sub.add_parser("show"); ps.add_argument("id")
    pm = sub.add_parser("mark"); pm.add_argument("id"); pm.add_argument("status")
    pm.add_argument("--severity"); pm.add_argument("--note"); pm.add_argument("--by")
    sub.add_parser("summary")
    pe = sub.add_parser("export"); pe.add_argument("--out"); pe.add_argument("--format", choices=["md", "json"], default="md")
    args = ap.parse_args()
    args.corpus = os.path.abspath(args.corpus or resolve_default_corpus())
    if not os.path.isdir(args.corpus):
        sys.exit(f"Corpus not found: {args.corpus}")
    {"init": cmd_init, "list": cmd_list, "show": cmd_show, "mark": cmd_mark,
     "summary": cmd_summary, "export": cmd_export}[args.cmd](args)


if __name__ == "__main__":
    main()
