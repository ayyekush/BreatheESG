import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  apiFetch,
  type DashboardStats,
  type DataSource,
  type IngestionRun,
} from "../api";

const SOURCE_LABELS: Record<string, string> = {
  sap_fuel: "SAP fuel & procurement",
  utility_electricity: "Electricity (utility portal)",
  travel_expense: "Corporate travel",
};

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [sources, setSources] = useState<DataSource[]>([]);
  const [runs, setRuns] = useState<IngestionRun[]>([]);
  const [sourceId, setSourceId] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [message, setMessage] = useState("");

  const load = async () => {
    const [s, ds, r] = await Promise.all([
      apiFetch<DashboardStats>("/api/dashboard/"),
      apiFetch<DataSource[]>("/api/data-sources/"),
      apiFetch<{ results?: IngestionRun[] } | IngestionRun[]>("/api/ingestion-runs/"),
    ]);
    setStats(s);
    setSources(ds);
    setRuns(Array.isArray(r) ? r : r.results || []);
    if (ds.length && !sourceId) setSourceId(String(ds[0].id));
  };

  useEffect(() => {
    load().catch(console.error);
  }, []);

  const onUpload = async (e: FormEvent) => {
    e.preventDefault();
    if (!file || !sourceId) return;
    const fd = new FormData();
    fd.append("data_source_id", sourceId);
    fd.append("file", file);
    setMessage("Uploading…");
    try {
      await apiFetch("/api/upload/", { method: "POST", body: fd });
      setMessage("Upload complete — refresh queues to review.");
      setFile(null);
      await load();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Upload failed");
    }
  };

  return (
    <div className="page">
      <h1>Overview</h1>
      <p className="lead">
        Upload CSV exports from SAP, your utility portal, or travel expenses. Parsed
        activities appear in review queues for analyst approval.
      </p>

      {stats && (
        <div className="stat-grid">
          <Link to="/review/pending" className="stat-card">
            <span className="stat-value">{stats.pending_count}</span>
            <span className="stat-label">Awaiting review</span>
          </Link>
          <Link to="/review/suspicious" className="stat-card warn">
            <span className="stat-value">{stats.suspicious_count}</span>
            <span className="stat-label">Needs attention</span>
          </Link>
          <Link to="/review/failed" className="stat-card danger">
            <span className="stat-value">{stats.failed_count}</span>
            <span className="stat-label">Failed / rejected</span>
          </Link>
          <div className="stat-card ok">
            <span className="stat-value">{stats.approved_count}</span>
            <span className="stat-label">Approved</span>
          </div>
        </div>
      )}

      <section className="panel">
        <h2>Upload new data</h2>
        <form className="upload-form" onSubmit={onUpload}>
          <label>
            Data source
            <select value={sourceId} onChange={(e) => setSourceId(e.target.value)}>
              {sources.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.source_type_label}
                </option>
              ))}
            </select>
          </label>
          <label>
            CSV file
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </label>
          <button className="btn primary" type="submit" disabled={!file}>
            Upload & parse
          </button>
        </form>
        {message && <p className="muted">{message}</p>}
      </section>

      <section className="panel">
        <h2>Recent ingestion runs</h2>
        <table className="data-table">
          <thead>
            <tr>
              <th>Source</th>
              <th>File</th>
              <th>Status</th>
              <th>Rows</th>
              <th>When</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => (
              <tr key={run.id}>
                <td>{SOURCE_LABELS[run.source_type] || run.data_source_label}</td>
                <td>{run.file_name}</td>
                <td>
                  <span className={`badge status-${run.status}`}>{run.status}</span>
                </td>
                <td>
                  {run.success_count}/{run.row_count}
                </td>
                <td>{new Date(run.created_at).toLocaleString()}</td>
              </tr>
            ))}
            {!runs.length && (
              <tr>
                <td colSpan={5} className="muted">
                  No runs yet — run <code>load_demo_data</code> or upload a CSV.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </section>
    </div>
  );
}
