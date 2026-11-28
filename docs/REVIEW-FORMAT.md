# Review format — shared between the web UI and a harness (pi, …)

The review state is a single JSON file, **`review.json`**, beside the corpus
(`cache/<project>/review.json`). It is the **shared contract** between the web interface and an
agent/harness: both read and write the same file, so a user can mark findings in the browser and the
agent can read those decisions — or the agent can record decisions and the user sees them in the UI.

## Schema (`mps-review-toolkit/review@1`)

```json
{
  "schema": "mps-review-toolkit/review@1",
  "project": "Alef",
  "corpusDir": "/abs/path/cache/Alef/export",
  "created": "2026-11-28T13:30:00",
  "updated": "2026-11-28T13:35:00",
  "findings": [
    {
      "id": "F-001",
      "key": "path/file.txt:24:EMPTY_CATCH",
      "pattern": "EMPTY_CATCH",
      "label": "Empty catch",
      "severity": "P3",
      "file": "module/model/Root.txt", "line": 24,
      "ref": "r:<model-uuid>(<model>)/<node-id>",
      "module": "…", "model": "…", "concept": "…",
      "snippet": "} catch (Exception e) {",
      "hint": "commented catch — possibly intentional",
      "status": "open",
      "reviewSeverity": null,
      "note": "",
      "reviewedBy": null,
      "reviewedAt": null
    }
  ]
}
```

- **`id`** (`F-001`, …) is stable within a review and is how the user/agent refer to a finding.
- **`severity`** is the scan's heuristic default; **`reviewSeverity`** overrides it after review.
- **`hint`** flags likely false positives (commented catch, JavaScript context, validator pattern).
- **`status`**: `open` | `confirmed` | `false-positive` | `fixed` | `wontfix`.
- **`note`**, **`reviewedBy`**, **`reviewedAt`** record the decision.

## Two sources: scan vs review

Findings have a **`source`** field:
- **`scan`** — raw pattern findings from `corpus-scan.py` (id `F-001`…, `pattern`, `snippet`, `hint`).
  Heuristic; needs triage.
- **`review`** — verified findings imported from a review document (id `B1`, `BL-11`, `V4-1`…, with
  `title`, `area`, and a full narrative **`description`**). These are the curated conclusions of a
  review (e.g. `CODE_REVIEW_FULL.md`), made browsable in the Findings tab.

Import a review document's findings:
```bash
python3 bin/corpus-import-review.py path/to/CODE_REVIEW_FULL.md --merge
```
This parses finding sections (`### B1 — Title (P1)`, `**V4-1 — Title (P2).**`), keeps the full
description, extracts the severity, area and any node reference, and merges them into `review.json`
(idempotent by id). In the UI, filter **source = review** to read the verified findings with their
descriptions; the scan findings remain available for triage.

## The closed review loop

```
mps/export.java        → corpus (*.txt + manifest.json)
bin/corpus-scan.py     → findings.json   (raw pattern scan + hints)
bin/corpus-review.py init → review.json  (adds review state, all "open")
        ┌──────────────────────────────┴──────────────────────────────┐
   web UI (Findings tab)                          harness / agent (pi)
   mark status/severity/note                      corpus-review.py mark …
        └──────────────────────────────┬──────────────────────────────┘
                                  review.json  (shared)
                                       │
                          corpus-review.py export → report.md
```

## Harness integration (three equivalent ways)

An agent can drive the review through any of these — they all read/write the same `review.json`:

### 1. CLI (simplest for a harness with shell access)
```bash
python3 bin/corpus-review.py init                       # create review.json from findings.json
python3 bin/corpus-review.py list --status open         # what needs attention
python3 bin/corpus-review.py list --severity P1         # by (effective) severity
python3 bin/corpus-review.py show F-001                 # one finding as JSON
python3 bin/corpus-review.py mark F-001 confirmed --severity P1 --note "real bug" --by <name>
python3 bin/corpus-review.py mark F-184 false-positive --note "JavaScript catch"
python3 bin/corpus-review.py summary                    # counts by status/severity
python3 bin/corpus-review.py export --out report.md     # markdown report grouped by status/severity
```

### 2. HTTP API (when the web server is running)
```
GET  /api/review                     → the review.json document
POST /api/review/mark                → {"id","status","severity"?,"note"?,"by"?}  updates a finding
GET  /api/review/export?format=md    → markdown report   (format=json for the doc)
```

### 3. Direct file access
Read/write `cache/<project>/review.json` directly (preserve `schema`; update `updated`).

## Communication pattern with the user

A convenient way for an agent to review *with* the user:

1. Run `corpus-review.py list --status open` (optionally filtered by severity/module).
2. Present the findings as a **numbered checklist** using their IDs, e.g.:
   > - **F-154 (P2)** RegelspraakInterpreter:65 — TODO: hoofdonderwerpen per regel.
   > - **F-184 (P3)** rapportage.txt:75 — empty catch *(hint: JavaScript)*.
   > Which are real, which are false positives?
3. Record the user's answers: `corpus-review.py mark F-154 confirmed --severity P1 --note "…"`,
   `corpus-review.py mark F-184 false-positive --note "JavaScript"`.
4. `corpus-review.py summary` to report progress; `export --out report.md` for the deliverable.

The user can also mark findings in the **web UI Findings tab** (status dropdown per row, or the
review box in the viewer); the agent then reads the same `review.json`. Hints help triage likely
false positives quickly.

## Notes

- The scan is **pattern-based**, not semantic: severities are heuristic and hints are suggestions.
  The review step (human or agent) is where findings become confirmed defects or false positives.
- `review.json` is generated/local (gitignored like the corpus). Re-running `init` preserves existing
  review decisions for scan findings whose `key` (file:line:pattern) still matches, **and keeps imported
  review-source findings** (source="review") — they are not dropped on re-init.
- Regenerate after model changes: `export.java` → `corpus-scan.py` → `corpus-review.py init`.
