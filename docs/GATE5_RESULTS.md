# Gate 5 Grafana verification

Executed locally December 3, 2026 (America/Chicago). [DEMO_MONITORING.md](DEMO_MONITORING.md) describes setup, presenter controls, panel meanings and limitations. Gate 5 adds current UI/bot scopes and observed event annotations to the existing application and independent recovery mechanisms.

## Scope and environment

Reused only the owned `timesheet-gate2-20261203` Compose project with its retained PostgreSQL, RabbitMQ, fixture and controller volumes. Added pinned Prometheus 3.2.1 and Grafana 11.6.0 with loopback ports 49090/43000 and persistent monitoring volumes. App/API remained on 48081/48001; DB/broker remained on the isolated Gate 2 ports. No AWS, VirtualBox or local Kubernetes operations occurred. No cloud result or automatic scaling is claimed.

The backend image contains API, publisher, worker and controller entry points. The host observer remains a separate operator process, with read-only Docker/SQL/log sampling and operator-scoped observation submission. App JWTs and publisher credentials cannot call Window/telemetry. UI views scope prepared users by acceptance time; bot views use exact accepted request IDs. Metrics have bounded labels and independent source timestamps; stale measurements disappear after ten seconds. Historical results remain explicitly separate.

Recovery and UI observations used one consumer, CPU limit .5 core, memory 256 MiB, rows-v1 base 1 second / .02 second per row / 18-second cap, with legacy delay/iterations zero. Real CSV rendering and modeled wait are separate. Monitoring and Docker exec add local observation overhead, so CPU graphs are operational observations rather than controlled rendering benchmarks. Local Prometheus and datasource resolution are both two seconds; Kubernetes source resolution is five seconds.

## Actual walkthroughs

| Check | Recorded result |
| --- | --- |
| Actual browser workflow | Logged in as prepared Alice, generated a monthly export, then an annual consolidated export alongside Grafana. Annual request `7564ca4f-630b-4d3d-b404-a97bb4a041ca`: 738-row download matched the persisted checksum and independent fixture oracle. Processing and completion screenshots were inspected; no browser page errors. |
| Publisher outage `3843016d-f25e-4dfa-86fc-e900b66360e9` | Eight accepted requests, 21 durable unpublished tasks while publisher stopped; API/broker stayed available. Restored and independently verified all 21 artifacts. |
| Broker outage `147d3f80-b2c4-4600-9d66-e92633c96ac7` | Eight accepted requests, thirteen durable tasks during outage; API remained ready and native broker queue telemetry disappeared. Restored and verified thirteen artifacts. |
| Worker recovery `dfe9b3ff-b96a-4b9c-87b3-7b464c33e8f1` | Eight requests, ten verified artifacts and the same task's commit/crash/redelivery/duplicate-ACK sequence. Initial observed screenshot caught stale operator telemetry under concurrent test activity; completed evidence was valid. |
| Final repeat `99b5bca8-c316-48e3-916b-5ba59ec325d6` | Fresh observed and completed views inspected after annotation catch-up/repeat-check corrections. Ten verified artifacts; one nonempty target result, cleared flag, ordered crash proof and running restarted consumer. |
| Normal / burst / normal | Eleven requests, 24 independently verified files; applied traffic and publication annotations aligned with actual admission/drain. Capacity stayed fixed at one consumer. |
| Query and annotation audit | Every dashboard target executed successfully. Kubernetes targets returned no local series. Final audit matched 148 event annotations to controller timestamps within one millisecond and found no duplicate hashed event identities. Datasource interval verified as two seconds through Grafana's API. |
| Observer interruption | Graceful Stop followed by expiry produced an empty `lab_demo_observed` query result, preserving missing data. Restart resumed annotation reconciliation. |

Screenshots include real-time demand/outbox/queue/capacity/resource and recovery views; they are retained with raw observations under ignored `artifacts/gate5-20261203/`. Requests/tasks differ because the seeded users have different jobs and mixed export modes. Bot-verification is unavailable for UI-only windows; the UI download has its own oracle evidence.

Sample coverage is retained at two-second evaluation steps from the successful UI walkthrough through final verification. The first coverage snapshot had 583/659 accepted-task evaluation slots and a longest 92-second gap, including intentional observer Stop/restart and controller/image recreation. DB-source-age diagnostics reached 13.8 seconds, while stale DB values were omitted. These are not independent two-second measurements or uninterrupted coverage. Short crashes can fall between scrapes; durable log/event proof supports the sampled graph. Resource peaks include container/Python startup and observation overhead.

## Checks and resolved failures

Final full pytest: **85 passed**, 26.52 seconds: 72 unit/control/fixture cases and thirteen real PostgreSQL/RabbitMQ integrations, using only dedicated `gate5_test` and `exports.test`. Six existing Starlette/httpx and Pika deprecation warnings remain. Ownership, snapshots, separate/consolidated modes, failed publication, concurrent duplicate persistence, commit-before-ACK redelivery and failed-result-commit no-ACK checks still pass. New tests cover scope/reset/freshness, individual source age, observer authorization, event replay, annotation lost acknowledgements/tag handling/bounded catch-up, repeated worker recovery and real PostgreSQL scope exclusion.

Ruff passes across backend/tools; format checks pass for changed Python files. A broader format check identified five pre-existing historical operator files; they were left unchanged. Application OpenAPI snapshot, changed PowerShell syntax, Node syntax, Compose configuration and static overlay/placement/equal-resource checks pass. The actual frontend browser flow passed on the unchanged frontend image; no frontend source/dependency change. Static Kubernetes rendering does not establish scheduling, service paths, policy enforcement or autoscaler behavior.

Resolved failures remain in evidence:

- Grafana's automatically installed Loki drilldown plugin was incompatible with the pinned server's React runtime, producing a blank dashboard. Disabled unused default plugin preinstallation and four drilldown apps; built-in panels then rendered without page errors. No monitoring version upgrade.
- The browser harness initially waited for an earlier export card and attempted a new window before accepted work was resolved. It now polls its exact request, waits for the idle boundary and verifies its exact download. Virtualized panels/canvas stat values required canvas/query-based waits and viewport captures.
- Grafana normalized colon-delimited event tags, collapsing distinct markers. Deterministic SHA-256 tags without colons plus exact local tag checks now reconcile each event. Archived the one legacy annotation, rewound only the annotation cursor and delivered retained events; application work was preserved.
- Sequential Docker/config sampling delayed database freshness. Independent source times, parallel resource/SQL sampling, immutable worker-config caching and bounded annotation catch-up reduce that pressure. Missing values remain visible as missing during load.
- Repeat `077ea545-b103-47bd-9dee-dbb444b8ccec` correctly preserved all ten verified artifacts but failed the old restart-counter-delta assertion: the manually restarted container finished at the same count as the preceding run. Current acceptance requires the same task's ordered crash proof plus a running consumer with an observed restart. The original failure is retained; the subsequent final repeat passed.

## Retention and next action

Local commits: 7ff8cbb contains scoped telemetry/observer/runtime signals; f5f8ff5 contains the dashboard, monitoring and audit tools. Final image identity is sha256:003d29e5bb498021f2aa34d67203a4f39dd46ce0886d2d318048badc58f6433c. All owned containers and the observer are stopped, all volumes retained and the pre-existing Docker engine left running. Before shutdown: three users, ten jobs, 2,268 entries, 313 checksum-valid results, zero pending work/flags, empty application queue, publisher defaults and one model-none worker. Final source image and stopped-baseline evidence are recorded in PROGRESS.md and the ignored source-linked public-evidence manifest. Private environment, fixture credentials, administrator password, service token and operator tokens are excluded from that inventory. Earlier failed attempts are retained separately and are not counted as successful first trials.

Gate 6 is next: full local rehearsal, manually allocated one/two/four Compose worker comparisons and static deployment/resource/KEDA configuration checks. The real one-to-four automatic capacity graph, cross-node behavior and remote observer delivery remain later AWS acceptance work. Existing course-environment acceptance and representative evaluation/report work remain open.
