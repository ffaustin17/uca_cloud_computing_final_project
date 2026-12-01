# Frontend

React/TypeScript single-page application built with Vite and Tailwind. Three deliberately separate operations: Jobs, Time entries (one job at a time), and Timesheets (range + selected jobs + output mode).

- [Architecture/navigation](ARCHITECTURE.md)
- Backend [HTTP contract](../backend/src/timesheet_lab/api/API.md)

Requires Node.js 22.12+ (Node 24 used during development). From this directory:

```sh
npm ci
npm run dev
npm run build
npm run test:e2e
```

Vite proxies `/api` to localhost:8000. Production static assets are served by the frontend container, which forwards `/api` to the API service. `package-lock.json` pins the install. API/publisher/worker remain separately running backend processes.

JWTs are held only in React memory. Reloading requires signing in again; signing out removes the local token without server-side revocation. Entry editor uses the browser timezone (shown beside the form); export calendar dates use the account timezone (shown in Timesheets). Signup defaults the account timezone to the browser's IANA zone.

The app downloads individual CSVs with authenticated fetch; no public artifact URLs or ZIP packaging. Empty outputs are labelled successful with no entries. Operational dashboards and failure controls are outside user views.

Browser tests require the running application; the local Docker stack is the default, or set `LAB_UI_URL` to the private EC2 frontend tunnel. Windows uses installed Edge in a fresh headless context; Linux needs `npx playwright install chromium`. The test signs up a unique account and exercises the three operations, selected-job and consolidated exports, empty files, downloads, and a mobile layout. `LAB_BROWSER_TIMEZONE` sets both browser and test account timezone (default UTC); use America/Chicago for the Conway presentation rehearsal. Artifacts, including a downloaded sample CSV, go to ignored `artifacts/browser/`. Do not overlap browser-generated exports with measured workload runs.
