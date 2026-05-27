import { FormEvent, useState } from "react";
import { ensureCsrf, login } from "../api";

export default function Login({ onLogin }: { onLogin: (user: Record<string, unknown>) => void }) {
  const [username, setUsername] = useState("analyst");
  const [password, setPassword] = useState("demo-analyst-2024");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      await ensureCsrf();
      const user = await login(username, password);
      onLogin(user);
    } catch {
      setError("Invalid username or password");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-card">
        <h1>Breathe ESG</h1>
        <p>Sign in to review emissions activity data</p>
        <form onSubmit={submit}>
          <div className="form-group">
            <label htmlFor="username">Username</label>
            <input id="username" value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" />
          </div>
          <div className="form-group">
            <label htmlFor="password">Password</label>
            <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
          </div>
          {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
          <button type="submit" className="btn btn-primary" style={{ width: "100%" }} disabled={loading}>
            {loading ? "Signing in…" : "Sign in"}
          </button>
        </form>
        <p style={{ marginTop: "1.5rem", fontSize: "0.8rem", color: "var(--muted)" }}>
          Demo: analyst / demo-analyst-2024 or admin / demo-admin-2024
        </p>
      </div>
    </div>
  );
}
