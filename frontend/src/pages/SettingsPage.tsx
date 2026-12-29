import { Link } from "react-router-dom";
import type { User } from "../types/api";

export function SettingsPage({ user, onLogout }: { user: User; onLogout: () => void }) {
  return (
    <section className="stack-lg">
      <h2 className="page-title">Settings</h2>
      <div className="card stack">
        <div>
          <div className="eyebrow">Signed in as</div>
          <div>{user.display_name}</div>
          <div className="muted small">{user.email}</div>
        </div>
        <button onClick={onLogout}>Log out</button>
      </div>
      <Link className="card row-link" to="/connect">
        <div>
          <strong>Connect an AI assistant</strong>
          <div className="muted small">Let your assistant read and plan your days.</div>
        </div>
        <span aria-hidden="true">›</span>
      </Link>
    </section>
  );
}
