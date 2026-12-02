import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";
import type { User } from "../types/api";

export function Layout({
  user,
  onLogout,
  children,
}: {
  user: User;
  onLogout: () => void;
  children: ReactNode;
}) {
  return (
    <main className="page">
      <header className="topbar">
        <h1 className="brand">Ascent</h1>
        <div className="muted small">
          {user.display_name} ·{" "}
          <button className="link small" onClick={onLogout}>
            Log out
          </button>
        </div>
      </header>
      <nav className="tabs">
        <NavLink to="/" end>
          Today
        </NavLink>
        <NavLink to="/fireflies">Fireflies</NavLink>
        <NavLink to="/jar">Jar</NavLink>
        <NavLink to="/progress">Progress</NavLink>
        <NavLink to="/connect">AI</NavLink>
      </nav>
      {children}
    </main>
  );
}
