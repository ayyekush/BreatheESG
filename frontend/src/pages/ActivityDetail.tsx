import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { getActivity, reviewActivity } from "../api";

export default function ActivityDetail({ user }: { user: Record<string, unknown> }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState<Record<string, unknown> | null>(null);
  const [note, setNote] = useState("");
  const [error, setError] = useState("");

  const load = () => {
    getActivity(Number(id)).then(setData);
  };

  useEffect(() => {
    load();
  }, [id]);

  const act = data?.activity as Record<string, unknown> | undefined;
  const isAdmin = user.role === "admin";
  const isLocked = act?.review_status === "locked";

  const doAction = async (action: string) => {
    setError("");
    try {
      await reviewActivity(Number(id), action, note);
      load();
      if (action === "approve" || action === "reject") {
        navigate(-1);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    }
  };

  if (!data || !act) return <p>Loading…</p>;

  const raw = act.raw_record as Record<string, unknown> | undefined;
  const actions = (data.actions as Array<Record<string, unknown>>) || [];
  const audits = (data.audit_trail as Array<Record<string, unknown>>) || [];

  return (
    <>
      <p>
        <Link to="/">← Dashboard</Link>
      </p>
      <h1>Activity record #{String(act.id)}</h1>
      <p style={{ color: "var(--muted)" }}>{String(act.description)}</p>

      <div className="detail-grid" style={{ marginTop: "1.5rem" }}>
        <div className="panel">
          <h3>Normalized emissions activity</h3>
          <table>
            <tbody>
              <tr><td>GHG scope</td><td>Scope {String(act.scope)} — {String(act.scope_label)}</td></tr>
              <tr><td>Category</td><td>{String(act.category).replace(/_/g, " ")}</td></tr>
              <tr><td>Quantity</td><td>{act.quantity != null ? `${act.quantity} ${act.unit}` : "—"}</td></tr>
              <tr><td>Reporting period</td><td>{String(act.period_start)} – {String(act.period_end)}</td></tr>
              <tr><td>Facility</td><td>{String(act.facility || "—")}</td></tr>
              <tr><td>Plant / meter</td><td>{String(act.plant || "—")}</td></tr>
              <tr><td>Reference</td><td>{String(act.external_reference || "—")}</td></tr>
              <tr><td>Review status</td><td>{String(act.review_status_label)}</td></tr>
            </tbody>
          </table>
        </div>
        <div className="panel">
          <h3>Original source row</h3>
          <pre className="json">{JSON.stringify(raw?.raw_payload || {}, null, 2)}</pre>
          {raw?.parse_errors && (raw.parse_errors as unknown[]).length > 0 && (
            <p style={{ color: "var(--danger)" }}>
              Parse errors: {(raw.parse_errors as string[]).join("; ")}
            </p>
          )}
        </div>
      </div>

      {!isLocked && (
        <div className="panel" style={{ marginTop: "1.5rem" }}>
          <h3>Analyst decision</h3>
          <div className="form-group">
            <label htmlFor="note">Note (optional, saved to audit trail)</label>
            <textarea id="note" rows={2} value={note} onChange={(e) => setNote(e.target.value)} />
          </div>
          <div className="actions-row">
            <button type="button" className="btn btn-primary" onClick={() => doAction("approve")}>
              Approve for reporting
            </button>
            <button type="button" className="btn btn-danger" onClick={() => doAction("reject")}>
              Reject
            </button>
            {isAdmin && (
              <button type="button" className="btn btn-ghost" onClick={() => doAction("lock")}>
                Lock for audit
              </button>
            )}
          </div>
          {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
        </div>
      )}

      <div className="detail-grid" style={{ marginTop: "1.5rem" }}>
        <div className="panel">
          <h3>Analyst actions</h3>
          {actions.length === 0 && <p style={{ color: "var(--muted)" }}>No actions yet</p>}
          <ul>
            {actions.map((a) => (
              <li key={String(a.id)} style={{ marginBottom: "0.5rem" }}>
                <strong>{String(a.action_type)}</strong> by {String(a.username)} —{" "}
                {new Date(String(a.created_at)).toLocaleString()}
                {a.note ? ` — ${String(a.note)}` : ""}
              </li>
            ))}
          </ul>
        </div>
        <div className="panel">
          <h3>Audit trail</h3>
          {audits.length === 0 && <p style={{ color: "var(--muted)" }}>No audit events</p>}
          <ul>
            {audits.map((e) => (
              <li key={String(e.id)} style={{ marginBottom: "0.5rem" }}>
                {String(e.event_type)} — {new Date(String(e.created_at)).toLocaleString()}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </>
  );
}
