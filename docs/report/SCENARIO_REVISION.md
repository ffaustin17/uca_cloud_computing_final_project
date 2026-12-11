# Scenario grounding and ten-page revision

The current edition follows the user's hard maximum of ten pages, including figures
and references. It replaces the twelve-page edition as the active submission copy.
Both earlier editions remain preserved in their separate artifact directories.

## Editorial priorities

The abstract now begins with two sentences about requesting a timesheet, preserving
the selected records and completing generation when users export together or a
component fails. Technical mechanisms follow that scenario.

The introduction begins with the familiar act of generating and downloading a
document. An employee selects a month of hours and requests a file for payroll;
the reader first sees the expected user experience. The next paragraph introduces
the straightforward synchronous implementation, simultaneous month-end exports,
resource contention and timeout uncertainty. This establishes the problem before
introducing asynchronous processing and the project's research objectives.

Conceptual examples are retained throughout the argument:

- A request commits before publication fails, leaving an accepted export undispatched.
- A file commits before its acknowledgement, requiring recovery to recognize the saved result.
- An employee edits an entry while an export waits, motivating immutable inputs.
- Ordinary traffic becomes an export burst, motivating demand-based worker capacity.
- A repeated click after a lost response motivates a request-level idempotency key.
- An uploaded object outlives a failed database update, motivating cross-storage reconciliation.

To make room, the revision removes repeated explanations and shortens release-version
lists, process internals, operator mechanics and deployment-troubleshooting details.
It preserves the cloud architecture, network/storage boundaries, worker allocations,
scaling policy, disclosed workload models, recovery evidence, earlier comparison,
limitations and proposed managed-service investigation. Main prose remains 12 point;
the cap is met through editing and composition.

## Evidence and production

The numerical evidence, table values, six figures and fifteen reference identities
are unchanged. The body, abstract and captions total 2,884 words. References begin
on a dedicated final page. The ten-page cap is checked against the rendered PDF
with `audit_submission.py --max-pages 10`; the audit also matches canonical prose
to the PDF and checks typography, figure numbering and reference links.

Current outputs are in `artifacts/report-ten-page-20261210/final/`, with a six-file
delivery bundle at `artifacts/report-ten-page-20261210/Timesheet_Report_Submission.zip`.
The supplementary evidence index supplies provenance; it does not continue the
report's discussion. No application, infrastructure or experiment changed.
