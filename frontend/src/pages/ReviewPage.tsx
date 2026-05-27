import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { apiFetch, type Activity, type AuditEvent } from "../api";
import { useAuth } from "../auth";

const QUEUE_TITLES: Record<string, string> = {
  pending: "Awaiting review",
  suspicious: "Needs attention",
  failed: "Failed or rejected rows",
  approved: "Approved activities",
};

const SOURCE_LABELS: Record<string, string> = {
  sap_fuel: "SAP fuel",
  utility_electricity: "Electricity",
  travel_expense: "Travel",
};

export default function ReviewPage() {
  const { queue = "pending", id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [items, setItems] = useState<Activity[]>([]);
  const [detail, setDetail] = useState<Activity | null>(null);
  const [audit, setAudit] = useState<AuditEvent[]>([]);
  const [notes, setNotes] = useState("");
  const [msg, setMsg] = useState("");

  const loadList = async () => {
    const data = await apiFetch<{ results?: Activity[] } | Activity[]>(
      `/api/activities/?queue=${queue}`,
    );
    setItems(Array.isArray(data) ? data : data.results || []);
  };

  const loadDetail = async (activityId: string) => {
    const d = await apiFetch<Activity>(`/api/activities/${activityId}/`);
    const a = await apiFetch<AuditEvent[]>(`/api/activities/${activityId}/audit/`);
    setDetail(d);
    setAudit(Array.isArray(a) ? a : []);
  };

  useEffect(() => {
    loadList().catch(console.error);
  }, [queue]);

  useEffect(() => {
    if (id) loadDetail(id).catch(console.error);
    else setDetail(null);
  }, [id]);

  const doReview = async (action: string) => {
    if (!detail) return;
    setMsg("");
    try {
      const updated = await apiFetch<Activity>(`/api/activities/${detail.id}/review/`, {
        method: "POST",
        body: JSON.stringify({ action, notes }),
      });
      setDetail(updated);
      setMsg(`Marked as ${action}`);
      await loadList();
      await loadDetail(String(detail.id));
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Action failed");
    }
  };

  const isAdmin = user?.role === "admin";
  const locked = detail?.review_status === "locked";

  return (
    <div className="page review-layout">
      <div className="review-list">
        <h1>{QUEUE_TITLES[queue] || "Review"}</h1>
        <ul className="activity-list">
          {items.map((a) => (
            <li key={a.id}>
              <Link
                to={`/review/${queue}/${a.id}`}
                className={String(a.id) === id ? "active" : ""}
              >
                <strong>
                  {SOURCE_LABELS[a.source_type] || a.source_type} · Scope {a.scope}
                </strong>
                <span>
                  {a.quantity} {a.unit} — {a.facility_plant || "No site"}
                </span>
                {a.is_suspicious && (
                  <span className="flag">{a.suspicious_flag_labels[0]}</span>
                )}
              </Link>
            </li>
          ))}
          {!items.length && <p className="muted">No items in this queue.</p>}
        </ul>
      </div>

      <div className="review-detail panel">
        {!detail ? (
          <p className="muted">Select a row to compare raw vs normalized data.</p>
        ) : (
          <>
            <header className="detail-header">
              <h2>{detail.description || "Activity"}</h2>
              <span className={`badge review-${detail.review_status}`}>
                {detail.review_status_label}
              </span>
            </header>

            {detail.suspicious_flag_labels.length > 0 && (
              <div className="alert warn">
                <strong>Flags:</strong> {detail.suspicious_flag_labels.join(" · ")}
              </div>
            )}

            <div className="compare-grid">
              <div>
                <h3>Normalized (for reporting)</h3>
                <dl className="kv">
                  <dt>Quantity</dt>
                  <dd>
                    {detail.quantity} {detail.unit}
                  </dd>
                  <dt>Period</dt>
                  <dd>
                    {detail.period_start} → {detail.period_end}
                  </dd>
                  <dt>GHG scope</dt>
                  <dd>{detail.scope_label}</dd>
                  <dt>Category</dt>
                  <dd>{detail.category}</dd>
                  <dt>Plant / site</dt>
                  <dd>{detail.facility_plant || "—"}</dd>
                </dl>
              </div>
              <div>
                <h3>Original row (source file)</h3>
                {detail.raw ? (
                  <pre className="raw-json">
                    {JSON.stringify(detail.raw.raw_data, null, 2)}
                  </pre>
                ) : (
                  <p className="muted">No raw row linked.</p>
                )}
                {detail.raw?.parse_errors?.length ? (
                  <div className="alert error">
                    Parse errors: {detail.raw.parse_errors.join("; ")}
                  </div>
                ) : null}
              </div>
            </div>

            {!locked && (
              <div className="actions">
                <label>
                  Analyst notes (optional)
                  <textarea value={notes} onChange={(e) => setNotes(e.target.value)} />
                </label>
                <div className="btn-row">
                  <button className="btn primary" type="button" onClick={() => doReview("approve")}>
                    Approve for reporting
                  </button>
                  <button className="btn danger" type="button" onClick={() => doReview("reject")}>
                    Reject row
                  </button>
                  {isAdmin && (
                    <button className="btn ghost" type="button" onClick={() => doReview("lock")}>
                      Lock for audit
                    </button>
                  )}
                </div>
              </div>
            )}
            {locked && isAdmin && (
              <button className="btn ghost" type="button" onClick={() => doReview("unlock")}>
                Unlock (admin)
              </button>
            )}
            {msg && <p className="muted">{msg}</p>}

            <section>
              <h3>Audit trail</h3>
              <ul className="audit-list">
                {audit.map((e) => (
                  <li key={e.id}>
                    <strong>{e.action}</strong> by {e.username || "system"} —{" "}
                    {new Date(e.created_at).toLocaleString()}
                    {e.notes && <span> — {e.notes}</span>}
                  </li>
                ))}
                {!audit.length && <li className="muted">No actions yet.</li>}
              </ul>
            </section>

            <button className="btn ghost" type="button" onClick={() => navigate(`/review/${queue}`)}>
              Close detail
            </button>
          </>
        )}
      </div>
    </div>
  );
}
