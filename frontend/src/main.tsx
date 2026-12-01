import { StrictMode, useMemo, useState } from "react";
import type { FormEvent } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  NavLink,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";
import { Api } from "./api";
import type { User } from "./types";
import { Jobs } from "./pages/Jobs";
import { TimeEntries } from "./pages/TimeEntries";
import { Timesheets } from "./pages/Timesheets";
import "./styles.css";

function App() {
  // Deliberately memory-only: reloading ends the local session. Server tokens
  // remain valid until expiry; this is not a token revocation mechanism.
  const [token, setToken] = useState("");
  const [user, setUser] = useState<User | null>(null);
  const api = useMemo(() => new Api(token), [token]);
  if (!user)
    return (
      <Authentication
        onLogin={(token, user) => {
          setToken(token);
          setUser(user);
        }}
      />
    );
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">t</span>
          <span>
            Timesheet<span className="brand-light"> Lab</span>
          </span>
        </div>
        <div className="sidebar-label">YOUR WORKSPACE</div>
        <nav>
          <NavLink to="/jobs">
            ▦ <span>Jobs</span>
          </NavLink>
          <NavLink to="/time-entries">
            ◷ <span>Time entries</span>
          </NavLink>
          <NavLink to="/timesheets">
            ▤ <span>Timesheets</span>
          </NavLink>
        </nav>
        <div className="sidebar-footer">
          <span className="avatar">
            {user.username.slice(0, 1).toUpperCase()}
          </span>
          <div>
            <strong>{user.username}</strong>
            <small>{user.timezone}</small>
          </div>
          <button
            className="logout"
            onClick={() => {
              setToken("");
              setUser(null);
            }}
          >
            Sign out
          </button>
        </div>
      </aside>
      <main className="workspace">
        <Routes>
          <Route path="/jobs" element={<Jobs api={api} />} />
          <Route path="/time-entries" element={<TimeEntries api={api} />} />
          <Route
            path="/timesheets"
            element={<Timesheets api={api} user={user} />}
          />
          <Route path="*" element={<Navigate to="/jobs" replace />} />
        </Routes>
        <footer className="page-footer">
          Timesheet Lab <span>Keep a clear record of your work.</span>
        </footer>
      </main>
    </div>
  );
}

function Authentication({
  onLogin,
}: {
  onLogin: (token: string, user: User) => void;
}) {
  const [signup, setSignup] = useState(false),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const data = new FormData(event.currentTarget),
      api = new Api();
    const username = String(data.get("username")),
      password = String(data.get("password"));
    try {
      if (signup)
        await api.request("/auth/signup", "POST", {
          username,
          password,
          email: data.get("email"),
          timezone: data.get("timezone"),
        });
      const login = await api.request<{ access_token: string }>(
        "/auth/login",
        "POST",
        { username, password },
      );
      const user = await new Api(login.access_token).request<User>("/auth/me");
      onLogin(login.access_token, user);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="auth-shell">
      <section className="auth-story">
        <div className="brand">
          <span className="brand-mark">t</span>Timesheet Lab
        </div>
        <div>
          <p className="eyebrow">A LITTLE MORE CLARITY</p>
          <h1>
            Your work.
            <br />
            Well accounted for.
          </h1>
          <p>
            One place for your jobs, your hours, and the timesheets that bring
            them together.
          </p>
        </div>
        <small>Built for the way you work.</small>
      </section>
      <section className="auth-form">
        <div>
          <p className="eyebrow">YOUR WORKSPACE AWAITS</p>
          <h2>{signup ? "Start your record" : "Welcome back"}</h2>
          <p className="muted">
            {signup
              ? "Create an account to organize your working hours."
              : "Sign in to pick up where you left off."}
          </p>
          <form onSubmit={submit}>
            <label>
              Username
              <input
                name="username"
                required
                minLength={3}
                maxLength={64}
                autoComplete="username"
              />
            </label>
            {signup && (
              <>
                <label>
                  Email
                  <input
                    name="email"
                    type="email"
                    required
                    autoComplete="email"
                  />
                </label>
                <label>
                  Timezone
                  <input
                    name="timezone"
                    required
                    defaultValue={
                      Intl.DateTimeFormat().resolvedOptions().timeZone
                    }
                  />
                </label>
              </>
            )}
            <label>
              Password
              <input
                name="password"
                type="password"
                required
                minLength={signup ? 8 : undefined}
                autoComplete={signup ? "new-password" : "current-password"}
              />
            </label>
            {error && (
              <p role="alert" className="error">
                {error}
              </p>
            )}
            <button className="primary" disabled={busy}>
              {busy ? "Please wait…" : signup ? "Create account" : "Sign in"}{" "}
              <span>→</span>
            </button>
          </form>
          <p className="auth-switch">
            {signup ? "Already have an account?" : "New here?"}{" "}
            <button
              onClick={() => {
                setSignup(!signup);
                setError("");
              }}
            >
              {signup ? "Sign in" : "Create an account"}
            </button>
          </p>
        </div>
      </section>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>,
);
