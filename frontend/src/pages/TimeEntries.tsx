import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Api } from "../api";
import type { Entry, Job } from "../types";

function localInput(iso: string) {
  const date = new Date(iso);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
}

export function TimeEntries({ api }: { api: Api }) {
  const [jobs, setJobs] = useState<Job[]>([]),
    [selected, setSelected] = useState(""),
    [entries, setEntries] = useState<Entry[]>([]);
  const [editing, setEditing] = useState<Entry | null>(null),
    [showForm, setShowForm] = useState(false);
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
    let active = true;
    setEntries([]);
    setShowForm(false);
    setEditing(null);
    if (selected)
      api
        .request<Entry[]>(`/jobs/${selected}/time-entries`)
        .then((e) => {
          if (active) setEntries(e);
        })
        .catch((e) => {
          if (active) setError(e.message);
        });
    return () => {
      active = false;
    };
  }, [api, selected]);
  const load = () =>
    api.request<Entry[]>(`/jobs/${selected}/time-entries`).then(setEntries);
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const data = new FormData(event.currentTarget);
    try {
      await api.request(
        `/jobs/${selected}/time-entries${editing ? `/${editing.id}` : ""}`,
        editing ? "PUT" : "POST",
        {
          started_at: new Date(String(data.get("started_at"))).toISOString(),
          ended_at: new Date(String(data.get("ended_at"))).toISOString(),
          notes: data.get("notes"),
        },
      );
      await load();
      setShowForm(false);
      setEditing(null);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function remove(entry: Entry) {
    if (
      !window.confirm(
        "Delete this time entry? Existing timesheets will keep their accepted data.",
      )
    )
      return;
    try {
      await api.request(`/jobs/${selected}/time-entries/${entry.id}`, "DELETE");
      await load();
    } catch (e) {
      setError((e as Error).message);
    }
  }
  const hours = entries.reduce(
    (total, e) =>
      total + (Date.parse(e.ended_at) - Date.parse(e.started_at)) / 3600000,
    0,
  );
  return (
    <>
      <header className="page-heading">
        <div>
          <p className="eyebrow">WORKSPACE / TIME ENTRIES</p>
          <h1>A record of your time</h1>
          <p className="muted">
            Choose a job and keep your working hours together.
          </p>
        </div>
        <button
          className="primary"
          disabled={!selected}
          onClick={() => {
            setEditing(null);
            setShowForm(true);
          }}
        >
          + Add time
        </button>
      </header>
      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}
      <section className="panel selection-panel">
        <label>
          Which job are you recording time for?
          <select
            value={selected}
            onChange={(e) => setSelected(e.target.value)}
          >
            <option value="">Select a job</option>
            {jobs.map((j) => (
              <option value={j.id} key={j.id}>
                {j.name}
                {j.archived ? " (archived)" : ""}
              </option>
            ))}
          </select>
        </label>
        <div className="entry-total">
          <strong>{hours.toFixed(2)}</strong>
          <span>hours recorded</span>
        </div>
      </section>
      {showForm && (
        <section className="panel">
          <div className="section-heading">
            <h2>{editing ? "Edit time entry" : "Record your work"}</h2>
            <button className="text-button" onClick={() => setShowForm(false)}>
              Close ✕
            </button>
          </div>
          <p className="muted small">
            Enter times in {Intl.DateTimeFormat().resolvedOptions().timeZone}.
          </p>
          <form key={editing?.id || "new"} onSubmit={save}>
            <div className="form-grid">
              <label>
                Start
                <input
                  type="datetime-local"
                  name="started_at"
                  required
                  defaultValue={editing ? localInput(editing.started_at) : ""}
                />
              </label>
              <label>
                End
                <input
                  type="datetime-local"
                  name="ended_at"
                  required
                  defaultValue={editing ? localInput(editing.ended_at) : ""}
                />
              </label>
              <label className="full-width">
                Notes <span className="optional">optional</span>
                <input
                  name="notes"
                  maxLength={2000}
                  defaultValue={editing?.notes}
                  placeholder="Anything you want to remember about this work"
                />
              </label>
            </div>
            <div className="form-actions">
              <button className="primary" disabled={busy}>
                {busy ? "Saving…" : "Save time entry"}
              </button>
            </div>
          </form>
        </section>
      )}
      {!selected ? (
        <section className="empty-state">
          <span>◷</span>
          <h2>One job at a time</h2>
          <p>Select a job above to view its entries or record more work.</p>
        </section>
      ) : entries.length === 0 ? (
        <section className="empty-state">
          <span>◷</span>
          <h2>A fresh page</h2>
          <p>
            No time entries for this job yet. Add your first working period.
          </p>
        </section>
      ) : (
        <section className="panel table-panel">
          <table>
            <thead>
              <tr>
                <th>Working period</th>
                <th>Duration</th>
                <th>Notes</th>
                <th>
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {entries.map((entry) => (
                <tr key={entry.id}>
                  <td>
                    <strong>
                      {new Date(entry.started_at).toLocaleDateString()}
                    </strong>
                    <small>
                      {new Date(entry.started_at).toLocaleTimeString([], {
                        hour: "2-digit",
                        minute: "2-digit",
                      })}{" "}
                      → {new Date(entry.ended_at).toLocaleString()}
                    </small>
                  </td>
                  <td>
                    {(
                      (Date.parse(entry.ended_at) -
                        Date.parse(entry.started_at)) /
                      3600000
                    ).toFixed(2)}{" "}
                    h
                  </td>
                  <td>{entry.notes || "—"}</td>
                  <td className="table-actions">
                    <button
                      className="text-button"
                      onClick={() => {
                        setEditing(entry);
                        setShowForm(true);
                      }}
                    >
                      Edit
                    </button>
                    <button
                      className="text-button"
                      onClick={() => remove(entry)}
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </>
  );
}
