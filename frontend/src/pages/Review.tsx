import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getActivities } from "../api";

const QUEUE_TITLES: Record<string, string> = {
  pending: "Ready for review",
  suspicious: "Needs attention",
  failed: "Failed imports",
  locked: "Locked records",
};

const REASON_LABELS: Record<string, string> = {
  missing_plant: "Missing site/plant",
  unit_outlier: "Unusual quantity",
  period_gap: "Long billing period",
  parse_failure: "Could not parse row",
};

export default function Review() {
  const { queue = "pending" } = useParams();
  const [data, setData] = useState<{ count: number; results: Array<Record<string, unknown>> } | null>(null);
  const [scope, setScope] = useState("");

  useEffect(() => {
    const params: Record<string, string> = {};
    if (scope) params.scope = scope;
    getActivities(queue, params).then(setData);
  }, [queue, scope]);

  if (!data) return <p>Loading…</p>;

  return (
    <>
      <h1>{QUEUE_TITLES[queue] || queue}</h1>
      <div className="filters">
        <select value={scope} onChange={(e) => setScope(e.target.value)}>
          <option value="">All scopes</option>
          <option value="1">Scope 1</option>
          <option value="2">Scope 2</option>
          <option value="3">Scope 3</option>
        </select>
        <span style={{ color: "var(--muted)" }}>{data.count} records</span>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Scope</th>
              <th>Category</th>
              <th>Site / facility</th>
              <th>Amount</th>
              <th>Period</th>
              <th>Flags</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {data.results.map((row) => (
              <tr key={String(row.id)}>
                <td>
                  <span className={`badge badge-scope-${row.scope}`}>Scope {String(row.scope)}</span>
                </td>
                <td>{String(row.category).replace(/_/g, " ")}</td>
                <td>{String(row.facility || row.plant || "—")}</td>
                <td>
                  {row.quantity != null ? `${row.quantity} ${row.unit}` : "—"}
                </td>
                <td>
                  {row.period_start
                    ? `${row.period_start}${row.period_end && row.period_end !== row.period_start ? ` – ${row.period_end}` : ""}`
                    : "—"}
                </td>
                <td>
                  {(row.suspicion_reasons as string[] | undefined)?.map((r) => (
                    <span key={r} className="badge badge-warn" style={{ marginRight: 4 }}>
                      {REASON_LABELS[r] || r}
                    </span>
                  ))}
                </td>
                <td>
                  <Link to={`/activity/${row.id}`}>Open</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
