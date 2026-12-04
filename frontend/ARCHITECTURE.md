# Frontend architecture and navigation

Release images serve `/version.json` with their baked release and source commit.
The release verifier compares that public identity to backend `/api/version` and
the actual container images. See [release operations](../docs/RELEASE.md).

| Module | Responsibility |
| --- | --- |
| `src/main.tsx` | Memory-only authentication, navigation, account boundary |
| `src/api.ts` | HTTP errors, bearer authentication, authenticated file download |
| `src/types.ts` | UI-facing HTTP response shapes |
| `src/pages/Jobs.tsx` | Job metadata, edit/archive/restore |
| `src/pages/TimeEntries.tsx` | One selected job's CRUD and duration summary |
| `src/pages/Timesheets.tsx` | Inclusive dates, arbitrary job selection, output modes, progress/files |
| `src/styles.css` | Tailwind import and responsive visual system |

API responses determine ownership/status; the browser does not calculate authoritative completion. Export polling runs every two seconds only while Timesheets is mounted; overlapping polls are suppressed and unmounted views ignore responses. Downloads send the bearer token before creating a temporary browser Blob URL.

Selections do not perform a date-eligibility lookup. All owned jobs, including archived ones, are selectable; header-only output is explicit. Selection plus output mode determines the number of tasks, while backend snapshots preserve accepted data. Date/time validation and ownership are enforced again in the API.

Frontend signup issues signup then login as two explicit HTTP operations. Protected state is not persisted to localStorage/sessionStorage. Token expiry produces an API error and the user can sign out/sign in again. A production identity/session system is outside this lab's scope.

Static production routing falls back to index.html; API paths proxy separately without that fallback. Keep the backend HTTP contract synchronized when changing response fields. Node tooling is needed to build assets, not to run the deployed frontend.
