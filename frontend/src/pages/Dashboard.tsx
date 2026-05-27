import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getDashboard, getDataSources, uploadCsv } from "../api";

const SOURCE_LABELS: Record<string, string> = {
  sap_fuel: "SAP Fuel & Procurement",
  utility_electricity: "Utility Electricity",
  travel_expense: "Corporate Travel",
};

export default function Dashboard() {
  const [stats, setStats] = useState<Record<string, unknown> | null>(null);
  const [sources, setSources] = useState<Array<{ id: number; source_type: string; name: string }>>([]);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState("");

  const load = () => {
    getDashboard().then(setStats);
    getDataSources().then(setSources);
  };

  useEffect(() => {
    load();
  }, []);

  const handleUpload = async (sourceId: number, file: File | null) => {
    if (!file) return;
    setUploading(true);
    setMessage("");
    try {
      const run = await uploadCsv(sourceId, file);
      setMessage(`Uploaded ${file.name} — ${run.success_count} rows OK, ${run.failed_count} failed, ${run.suspicious_count} flagged`);
      load();
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  if (!stats) return <p>Loading dashboard…</p>;

  const runs = (stats.ingestion_runs as Array<Record<string, unknown>>) || [];

  return (
    <>
      <h1>Emissions data dashboard</h1>

      <div className="card-grid">
        <Link to="/review/pending" className="stat-card pending" style={{ textDecoration: "none", color: "inherit" }}>
          <div className="label">Ready for review</div>
          <div className="value">{String(stats.pending_review)}</div>
        </Link>
        <Link to="/review/suspicious" className="stat-card suspicious" style={{ textDecoration: "none", color: "inherit" }}>
          <div className="label">Needs attention</div>
          <div className="value">{String(stats.suspicious)}</div>
        </Link>
        <Link to="/review/failed" className="stat-card failed" style={{ textDecoration: "none", color: "inherit" }}>
          <div className="label">Failed imports</div>
          <div className="value">{String(stats.failed_parse)}</div>
        </Link>
        <Link to="/review/locked" className="stat-card locked" style={{ textDecoration: "none", color: "inherit" }}>
          <div className="label">Locked (audit)</div>
          <div className="value">{String(stats.locked)}</div>
        </Link>
      </div>

      <h2 style={{ fontSize: "1.1rem", marginBottom: "1rem" }}>Upload source file</h2>
      {sources.map((src) => (
        <div key={src.id} className="upload-zone">
          <strong>{SOURCE_LABELS[src.source_type] || src.name}</strong>
          <p style={{ fontSize: "0.85rem" }}>CSV export from {src.name}</p>
          <input
            type="file"
            accept=".csv"
            disabled={uploading}
            onChange={(e) => handleUpload(src.id, e.target.files?.[0] || null)}
          />
        </div>
      ))}
      {message && <p style={{ color: "var(--accent)" }}>{message}</p>}

      <h2 style={{ fontSize: "1.1rem", margin: "2rem 0 1rem" }}>Recent ingestion runs</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Source</th>
              <th>File</th>
              <th>Status</th>
              <th>Rows</th>
              <th>OK</th>
              <th>Failed</th>
              <th>Flagged</th>
              <th>When</th>
            </tr>
          </thead>
          <tbody>
            {runs.length === 0 && (
              <tr>
                <td colSpan={8}>No uploads yet — try sample files in samples/</td>
              </tr>
            )}
            {runs.map((r) => (
              <tr key={String(r.id)}>
                <td>{SOURCE_LABELS[String(r.source_type)] || String(r.source_type)}</td>
                <td>{String(r.original_filename)}</td>
                <td>{String(r.status_label || r.status)}</td>
                <td>{String(r.row_count)}</td>
                <td>{String(r.success_count)}</td>
                <td>{String(r.failed_count)}</td>
                <td>{String(r.suspicious_count)}</td>
                <td>{new Date(String(r.started_at)).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
