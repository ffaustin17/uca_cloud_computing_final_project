import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Api } from "../api";
import type { ExportRequest, Job, User } from "../types";

export function Timesheets({ api, user }: { api: Api; user: User }) {
  const [jobs, setJobs] = useState<Job[]>([]),
    [selected, setSelected] = useState<string[]>([]);
  const [exports, setExports] = useState<ExportRequest[]>([]),
    [mode, setMode] = useState("separate");
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  useEffect(() => {
    let active = true;
    api
      .request<Job[]>("/jobs")
      .then((j) => {
        if (active) setJobs(j);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [api]);
  useEffect(() => {
    let active = true,
      running = false;
    async function poll() {
      if (running) return;
      running = true;
      try {
        const rows = await api.request<ExportRequest[]>("/exports");
        if (active) setExports(rows);
      } catch (e) {
        if (active) setError((e as Error).message);
      } finally {
        running = false;
      }
    }
    void poll();
    const timer = setInterval(poll, 2000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [api]);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    const data = new FormData(event.currentTarget);
    try {
      await api.request("/exports", "POST", {
        job_ids: selected,
        start_date: data.get("start_date"),
        end_date: data.get("end_date"),
        output_mode: mode,
      });
      setExports(await api.request<ExportRequest[]>("/exports"));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <header className="page-heading">
        <div>
          <p className="eyebrow">WORKSPACE / TIMESHEETS</p>
          <h1>Your hours, ready to share</h1>
          <p className="muted">
            Choose the period and jobs. We’ll put the timesheets together.
          </p>
        </div>
        <span className="badge neutral">CSV exports</span>
      </header>
      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}
      <form className="panel export-builder" onSubmit={submit}>
        <div className="section-heading">
          <h2>Create a timesheet</h2>
          <span className="muted small">Dates use {user.timezone}</span>
        </div>
        <div className="form-grid">
          <label>
            From
            <input name="start_date" type="date" required />
          </label>
          <label>
            Through
            <input name="end_date" type="date" required />
          </label>
        </div>
        <div className="section-heading job-selection-heading">
          <h3>Include these jobs</h3>
          <button
            type="button"
            className="text-button"
            onClick={() =>
              setSelected(
                selected.length === jobs.length ? [] : jobs.map((j) => j.id),
              )
            }
          >
            {selected.length === jobs.length && jobs.length
              ? "Clear selection"
              : "Select all"}
          </button>
        </div>
        <div className="checkbox-grid">
          {jobs.length === 0 ? (
            <p className="muted">Add a job in Jobs to get started.</p>
          ) : (
            jobs.map((job) => (
              <label
                className={`job-checkbox ${selected.includes(job.id) ? "selected" : ""}`}
                key={job.id}
              >
                <input
                  type="checkbox"
                  checked={selected.includes(job.id)}
                  onChange={(e) =>
                    setSelected(
                      e.target.checked
                        ? [...selected, job.id]
                        : selected.filter((id) => id !== job.id),
                    )
                  }
                />
                <span>
                  <strong>{job.name}</strong>
                  <small>
                    {job.position ||
                      (job.archived ? "Archived job" : "Work relationship")}
                  </small>
                </span>
              </label>
            ))
          )}
        </div>
        <fieldset>
          <legend>How would you like your files?</legend>
          <div className="output-options">
            <label className={mode === "separate" ? "selected" : ""}>
              <input
                type="radio"
                name="mode"
                checked={mode === "separate"}
                onChange={() => setMode("separate")}
              />
              <span>
                <strong>Separate timesheets</strong>
                <small>One CSV for each selected job</small>
              </span>
            </label>
            <label className={mode === "consolidated" ? "selected" : ""}>
              <input
                type="radio"
                name="mode"
                checked={mode === "consolidated"}
                onChange={() => setMode("consolidated")}
              />
              <span>
                <strong>Consolidated timesheet</strong>
                <small>All selected jobs in a single CSV</small>
              </span>
            </label>
          </div>
        </fieldset>
        <div className="builder-footer">
          <p>Jobs without entries produce a file with column headers only.</p>
          <button className="primary" disabled={busy || selected.length === 0}>
            {busy ? "Requesting…" : "Generate timesheets"} <span>→</span>
          </button>
        </div>
      </form>
      <div className="section-heading">
        <h2>Recent exports</h2>
        <span className="muted small">Progress updates automatically</span>
      </div>
      {exports.length === 0 ? (
        <section className="empty-state compact">
          <h3>Your exports will appear here</h3>
          <p>
            Accepted timesheets keep the data as it was when you requested them.
          </p>
        </section>
      ) : (
        <div className="export-list">
          {exports.map((request) => (
            <article className="panel export-card" key={request.id}>
              <div className="export-card-top">
                <div>
                  <h3>
                    {request.output_mode === "separate"
                      ? "Separate timesheets"
                      : "Consolidated timesheet"}
                  </h3>
                  <p className="muted small">
                    {request.start_date} — {request.end_date} ·{" "}
                    {request.jobs.map((j) => j.name).join(", ")}
                  </p>
                </div>
                <span
                  className={`badge ${request.status === "completed" ? "" : request.status === "failed" ? "failure" : "pending"}`}
                >
                  {request.completed}/{request.total} ready
                </span>
              </div>
              <div className="export-files">
                {request.tasks.map((task) => (
                  <div key={task.id}>
                    <span className="file-icon">▤</span>
                    <div>
                      <strong>
                        {task.filename ||
                          request.jobs.find((j) => j.id === task.job_id)
                            ?.name ||
                          "Consolidated timesheet"}
                      </strong>
                      <small>
                        {task.status === "completed"
                          ? task.row_count === 0
                            ? "Completed — no entries"
                            : `${task.row_count} entries · Ready to download`
                          : task.status === "failed"
                            ? `Failed: ${task.error || "Processing error"}`
                            : "Preparing your timesheet…"}
                      </small>
                    </div>
                    {task.status === "completed" && (
                      <button
                        className="secondary"
                        onClick={() =>
                          api
                            .download(request.id, task.id, task.filename!)
                            .catch((e) => setError(e.message))
                        }
                      >
                        Download ↓
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </article>
          ))}
        </div>
      )}
    </>
  );
}
