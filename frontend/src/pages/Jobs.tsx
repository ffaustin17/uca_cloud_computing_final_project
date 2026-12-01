import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Api } from "../api";
import type { Job } from "../types";

export function Jobs({ api }: { api: Api }) {
  const [jobs, setJobs] = useState<Job[]>([]),
    [editing, setEditing] = useState<Job | null>(null);
  const [form, setForm] = useState(false),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const load = () => api.request<Job[]>("/jobs").then(setJobs);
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
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const data = new FormData(event.currentTarget);
    try {
      await api.request(
        editing ? `/jobs/${editing.id}` : "/jobs",
        editing ? "PUT" : "POST",
        {
          name: data.get("name"),
          position: data.get("position"),
          description: data.get("description"),
          start_date: data.get("start_date") || null,
          archived: editing?.archived || false,
        },
      );
      await load();
      setForm(false);
      setEditing(null);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function archive(job: Job) {
    try {
      const { id: _id, ...body } = job;
      await api.request(`/jobs/${job.id}`, "PUT", {
        ...body,
        archived: !job.archived,
      });
      await load();
    } catch (e) {
      setError((e as Error).message);
    }
  }
  const active = jobs.filter((j) => !j.archived);
  return (
    <>
      <header className="page-heading">
        <div>
          <p className="eyebrow">WORKSPACE / JOBS</p>
          <h1>Your jobs</h1>
          <p className="muted">
            Every place you work, with a place of its own.
          </p>
        </div>
        <button
          className="primary"
          onClick={() => {
            setEditing(null);
            setForm(true);
          }}
        >
          + Add a job
        </button>
      </header>
      {error && (
        <div role="alert" className="error">
          {error}
        </div>
      )}
      <div className="summary-strip">
        <div>
          <strong>{active.length.toString().padStart(2, "0")}</strong>
          <span>Active jobs</span>
        </div>
        <div>
          <strong>
            {jobs
              .filter((j) => j.archived)
              .length.toString()
              .padStart(2, "0")}
          </strong>
          <span>Archived jobs</span>
        </div>
        <p>
          A job can be a company, an organization,
          <br />
          or work you do for yourself.
        </p>
      </div>
      {form && (
        <section className="panel">
          <div className="section-heading">
            <h2>{editing ? "Edit job" : "A new work relationship"}</h2>
            <button className="text-button" onClick={() => setForm(false)}>
              Close ✕
            </button>
          </div>
          <form onSubmit={save} key={editing?.id || "new"}>
            <div className="form-grid">
              <label>
                Company or job name
                <input
                  name="name"
                  required
                  maxLength={120}
                  defaultValue={editing?.name}
                  placeholder="e.g. Acme Corporation"
                />
              </label>
              <label>
                Your position
                <input
                  name="position"
                  maxLength={120}
                  defaultValue={editing?.position}
                  placeholder="e.g. Software Engineering Intern"
                />
              </label>
              <label>
                Start date <span className="optional">optional</span>
                <input
                  type="date"
                  name="start_date"
                  defaultValue={editing?.start_date || ""}
                />
              </label>
              <label>
                Description <span className="optional">optional</span>
                <input
                  name="description"
                  maxLength={2000}
                  defaultValue={editing?.description}
                />
              </label>
            </div>
            <div className="form-actions">
              <button className="primary" disabled={busy}>
                {busy ? "Saving…" : "Save job"}
              </button>
            </div>
          </form>
        </section>
      )}
      <div className="section-heading">
        <h2>Work relationships</h2>
        <span className="muted">{jobs.length} total</span>
      </div>
      {jobs.length === 0 ? (
        <section className="empty-state">
          <span>▦</span>
          <h2>Make room for your first job</h2>
          <p>
            Add a company or work relationship, then record your time in Time
            entries.
          </p>
        </section>
      ) : (
        <div className="job-grid">
          {jobs.map((job) => (
            <article
              className={`job-card ${job.archived ? "archived" : ""}`}
              key={job.id}
            >
              <div className="job-card-top">
                <span className="company-icon">
                  {job.name.slice(0, 2).toUpperCase()}
                </span>
                <span className={`badge ${job.archived ? "neutral" : ""}`}>
                  {job.archived ? "Archived" : "Active"}
                </span>
              </div>
              <h2>{job.name}</h2>
              <p className="muted">
                {job.position || "Position not specified"}
              </p>
              <p className="job-description">
                {job.description ||
                  "Your hours and timesheets are organized under this job."}
              </p>
              <div className="job-card-bottom">
                <span>
                  {job.start_date ? `Since ${job.start_date}` : "No start date"}
                </span>
                <div>
                  <button
                    className="text-button"
                    onClick={() => {
                      setEditing(job);
                      setForm(true);
                    }}
                  >
                    Edit
                  </button>
                  <button className="text-button" onClick={() => archive(job)}>
                    {job.archived ? "Restore" : "Archive"}
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </>
  );
}
