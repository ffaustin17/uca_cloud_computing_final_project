# Project report

The accepted argument and production gates are in [REPORT_PLAN.md](../REPORT_PLAN.md).
The editable canonical text, figure placements, tables and numbered references are
in [manuscript.json](manuscript.json). The central argument concerns reliability
and scalability in event-driven document generation.

## Deliverables

Local generated outputs live under `artifacts/report-20261210/final/`:

- `Timesheet_Cloud_Computing_Report.docx`: editable, structured Word report.
- `Timesheet_Cloud_Computing_Report.pdf`: matching rendered submission copy.
- `Report_Evidence_Index.txt`: archive identities, selected run locators and source checks.
- `Report_Evidence_Data.json` and `Earlier_Allocation_Trials.csv`: selected, sanitized measurements.

The report is nine pages including references. Supplementary evidence files do not
extend the report's narrative. Private raw archives and runtime environments stay
outside the submission bundle and Git history. The reference to the public source
repository does not imply that private evidence archives are available there.

## Reproduction

The tools in `tools/report/` read retained evidence without connecting to AWS:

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

The underlying experiments remain separately identified: December 1 two-node,
forty-task modeled concurrency trials; December 6-7 three-node, nonempty-history
recovery and elasticity trials. No new performance or availability claim follows
from successful document regeneration.
