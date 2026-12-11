# Project report

The accepted argument and production gates are in [REPORT_PLAN.md](../REPORT_PLAN.md).
The editable canonical text, figure placements, tables and numbered references are
in [manuscript.json](manuscript.json). The central argument concerns reliability
and scalability in event-driven document generation. The current editorial
direction is recorded in [SCENARIO_REVISION.md](SCENARIO_REVISION.md); the earlier
sentence-by-sentence assessment is in [LINE_EXPANSION_REVIEW.md](LINE_EXPANSION_REVIEW.md).

## Deliverables

The current ten-page edition with the explicit GitHub citation lives under
`artifacts/report-github-evidence-20261210/final/`:

- `Timesheet_Cloud_Computing_Report.docx`: editable, structured Word report.
- `Timesheet_Cloud_Computing_Report.pdf`: matching rendered submission copy.
- `Report_Evidence_Index.txt`: archive identities, selected run locators and source checks.
- `Report_Evidence_Data.json` and `Earlier_Allocation_Trials.csv`: selected, sanitized measurements.
- The repository's [public evidence index](../../evidence/report-20261210/README.md)
  supplies recorded run data, plots, an actual synthetic download and offline verification.

The report is ten pages including references, matching the user's current hard cap.
The original nine-page edition remains under `artifacts/report-20261210/`; the
twelve-page sentence-expansion edition remains under `artifacts/report-flow-review-20261210/`.
The preceding ten-page edition remains under `artifacts/report-ten-page-20261210/`.
The current bundle is `artifacts/report-github-evidence-20261210/Timesheet_Report_Submission.zip`.
Supplementary evidence and review files do not
extend the report's narrative. Private raw archives and runtime environments stay
outside the submission bundle and Git history. Reference [5] links the GitHub
repository, whose evidence index maps report claims to public measurements and
recorded verification. It no longer depends on an accompanying private archive.

## Reproduction

The public evidence can be verified without private archives or cloud access:

```powershell
python tools/report/verify_public_evidence.py --figure-data artifacts/public-report/figure-data.json
python tools/report/build_figures.py --evidence artifacts/public-report/figure-data.json --output-dir artifacts/public-report/figures
```

`export_public_evidence.py` is a maintainer tool that projects retained private
records into the committed public schema. It is unnecessary for fresh-clone
verification. The earlier archive-based tools remain available for provenance checks:

1. `audit_evidence.py` verifies archive hashes and derives measurements.
2. `audit_sources.py` opens the fifteen cited URLs and records identities and claim support.
3. `build_figures.py` draws original grayscale diagrams and empirical exhibits.
4. `build_report.py` authors native Word text, tables, captions and reference links.
5. `package_evidence.py` emits a field-whitelisted evidence companion.
6. Render the DOCX to PDF with the Documents renderer, then inspect every page.
7. `audit_submission.py` verifies the final DOCX/PDF structure and typography.

Use Python with `python-docx`, `reportlab`, `pdfplumber` and `pypdf`, plus Poppler and
LibreOffice for rendering. This run used the bundled Codex Python/dependencies and
a checksum-verified isolated LibreOffice 25.8.7 administrative image. The figure
tool records the bundled runtime path and Windows font paths used for this build.
Source access needs network connectivity; evidence and document generation are local.

For the current edition, preserve earlier output directories by passing explicit paths:

```powershell
python tools/report/verify_public_evidence.py --figure-data artifacts/report-github-evidence-20261210/figure-data.json
python tools/report/build_figures.py --evidence artifacts/report-github-evidence-20261210/figure-data.json --output-dir artifacts/report-github-evidence-20261210/figures
python tools/report/build_report.py --output-dir artifacts/report-github-evidence-20261210/final --figure-dir artifacts/report-github-evidence-20261210/figures
# Render this DOCX to the matching PDF before packaging or auditing it.
python tools/report/package_evidence.py --output-dir artifacts/report-github-evidence-20261210/final --pages 10
python tools/report/audit_submission.py --output-dir artifacts/report-github-evidence-20261210/final --review-dir artifacts/report-github-evidence-20261210 --max-pages 10
```

The submission audit also checks that every canonical prose passage appears in
the rendered PDF, preventing an older PDF from passing solely on its layout.
The current edition requires the `--max-pages 10` check.

The underlying experiments remain separately identified: December 1 two-node,
forty-task modeled concurrency trials; December 6-7 three-node, nonempty-history
recovery and elasticity trials. No new performance or availability claim follows
from successful document regeneration.
