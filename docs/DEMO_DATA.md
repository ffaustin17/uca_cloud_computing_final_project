# Repeatable demonstration data and calibration

The Gate 2 fixture, work-history-v1 with seed 6397, covers June 1, 2025 through November 30, 2026 in America/Chicago. It creates separate accounts, jobs and meaningful work histories through the ordinary application API. Generate the dataset before timed demonstrations.

| Persona | Work pattern | Jobs | Entries |
| --- | --- | --- | --- |
| Alice | Consulting across uneven client workloads, weekday blocks and lunch breaks | 5 | 1,096 |
| Bob | Contract development, longer weekday blocks | 3 | 738 |
| Charlie | Evening/weekend events and tutoring, plus two overnight shifts | 2 | 434 |

Entries are non-overlapping within a persona, have positive whole-minute durations and include varied notes, start times and seeded leave. The calendar spans eighteen months. Monthly, quarterly and annual windows end November 30, 2026. All ordinary report periods contain data; selected individual jobs can legitimately have no rows in narrower windows.

## Preparing and resuming data

Start an isolated Compose stack with dedicated volumes/ports. Run commands from repository root using the installed backend environment. The example endpoint is the Gate 2 API port; use the API endpoint belonging to your intended isolated project.

```powershell
$fixtureArgs = @(
  '--state-file', 'artifacts/demo-data/private.json',
  '--namespace', 'rehearsal_v1',
  '--base-url', 'http://127.0.0.1:48001'
)
backend/.venv/Scripts/python.exe -m timesheet_lab.demo.data_cli seed @fixtureArgs --output artifacts/demo-data/seed-first.json
```

The tool generates independent passwords and saves them before signup in the private state file. Output contains public counts/fingerprints and evidence locations. Credentials/tokens are never included in the public report. Keep private state outside Git and preserve it to resume the same accounts. CLI paths must be under ignored artifacts/.

Repeat seed with the same arguments and a fresh output filename. Existing expected records are reused, missing records are added, and a successful completed repeat reports zero created entries. Changed seed/version/namespace/endpoint is rejected for an existing state file. Use a new namespace/state file for a new dataset. Edited or extra fixture entries, duplicate jobs or changed account/job identities cause a refusal; the tool does not delete or overwrite them.

An interrupted POST is reconciled by reading the actual saved entry identities before resuming. A hard-killed seeder can leave its private state .lock file; confirm no seeder is active before removing only that lock. It never purges accepted work or resets a database.

## Independent export verification

```powershell
backend/.venv/Scripts/python.exe -m timesheet_lab.demo.data_cli verify @fixtureArgs --output artifacts/demo-data/verify.json
```

By default this checks all three users, three date ranges and both output modes: eighteen requests producing thirty-nine tasks. Use --persona alice and/or --period quarter to select a smaller check. Each task download is checked against fixture-derived field values, row count, elapsed seconds, saved checksum and the download checksum header. Accepted IDs are saved before polling so interrupted verification retains its work identities.

The expectation oracle does not call the production renderer, interval helper or saved snapshot. It clips original fixture intervals using Unix seconds and compares CSV records as multisets. The known Charlie shifts contribute three hours across the November clock change and two hours before the November month-end boundary. Real-service tests verify exports retain these original values after source edits.

Separate mode creates one task per selected job. Consolidated mode creates one task containing all selected rows. Distinct tasks can have identical bytes/checksums; uniqueness is enforced by task identity.

## Request mix for the later traffic controller

export_choice(persona, sequence) supplies a repeatable five-separate/one-consolidated cycle. Separate requests rotate the selected-job subset and use monthly/quarterly windows; the sixth request selects all jobs for a consolidated annual report. Job counts and data density vary by user. The controller can stagger independent sequences; Gate 3 owns actual submission scheduling and live pacing.

## Rendering calibration

```powershell
backend/.venv/Scripts/python.exe -m timesheet_lab.demo.calibration --output artifacts/demo-data/calibration.json --repeats 30
```

The command renders thirty repetitions of each of thirty-nine task cases. It verifies deterministic output and independent fixture expectations, then saves raw render samples, median/p95 times, row counts, checksums and proposed row-model waits. It does not sleep or claim a CPU speedup. Run it against a fresh output filename.

Actual local rendering on December 3 was submillisecond to several milliseconds for these inputs, so a visible document-generation stage needs an explicit service-time model. WORK_MODEL=rows-v1 adds one second plus 0.02 seconds per actual output row, capped at eighteen seconds by default. Its implementation hard-limits the configurable maximum to thirty seconds and rejects mixing with legacy fixed-delay/iteration controls. Defaults leave the model disabled. Rendering and modeled wait are measured separately, outside database locks, and completed redeliveries skip both.

The calibration report includes the exact six-request mix and candidate normal/busy/burst per-user intervals of 30/10/3 seconds. Across all three users these offer 0.411/1.233/4.11 modeled service-seconds per second. They are sizing estimates for Gate 3/6 calibration, not observed autoscaling or CPU throughput.

For a live size/concurrency check, configure two real consumers with the default rows-v1 settings and run:

```powershell
backend/.venv/Scripts/python.exe -m timesheet_lab.demo.size_check --state-file artifacts/demo-data/private.json --output artifacts/demo-data/size-check.json
```

This starts Alice's 738-row annual consolidated export, waits until it is processing, then submits Bob's 36-row monthly export. It requires Bob to finish while Alice remains processing, validates both files against fixture expectations, records acceptance-to-commit times, and retains accepted IDs on failure. Worker counts are operator-configured; this is actual consumer concurrency with modeled service time. It neither provisions nor proves Kubernetes autoscaling.

The same snapshot and output mode always determine the same task row count. A consolidated report includes all selected rows; separate reports each bear their own selected job's rows. Keep fixture version, seed, request schedule, model settings and per-worker resources fixed within comparisons. Local measurements remain separate from AWS evidence.
