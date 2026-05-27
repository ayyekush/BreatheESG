import { Link, useLocation } from "react-router-dom";
import { useAuth } from "../auth";
import type { ReactNode } from "react";

const NAV = [
  { to: "/", label: "Dashboard" },
  { to: "/review/pending", label: "Pending review" },
  { to: "/review/suspicious", label: "Needs attention" },
  { to: "/review/failed", label: "Failed rows" },
];

export default function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const loc = useLocation();

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark">B</span>
          <div>
            <strong>Breathe ESG</strong>
            <small>Activity review</small>
          </div>
        </div>
        <nav className="nav">
          {NAV.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              className={loc.pathname === item.to ? "active" : ""}
            >
              {item.label}
            </Link>
          ))}
        </nav>
        <div className="user-chip">
          <span>
            {user?.first_name || user?.username} · {user?.tenant}
          </span>
          <button type="button" className="btn ghost" onClick={() => logout()}>
            Sign out
          </button>
        </div>
      </header>
      <main className="main">{children}</main>
    </div>
  );
}
