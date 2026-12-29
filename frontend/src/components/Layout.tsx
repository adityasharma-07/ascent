import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";
import { FireflyIcon, GearIcon, JarIcon, ProgressIcon, TodayIcon } from "./icons";

const TABS = [
  { to: "/", label: "Today", icon: <TodayIcon />, end: true },
  { to: "/fireflies", label: "Fireflies", icon: <FireflyIcon /> },
  { to: "/progress", label: "Progress", icon: <ProgressIcon /> },
  { to: "/jar", label: "Jar", icon: <JarIcon /> },
];

export function Layout({ children }: { children: ReactNode }) {
  return (
    <main className="page">
      <header className="topbar">
        <h1 className="brand">Ascent</h1>
        <NavLink to="/settings" className="icon-button" aria-label="Settings">
          <GearIcon />
        </NavLink>
      </header>
      {children}
      <nav className="tabbar" aria-label="Main">
        {TABS.map((tab) => (
          <NavLink key={tab.to} to={tab.to} end={tab.end}>
            {tab.icon}
            <span>{tab.label}</span>
          </NavLink>
        ))}
      </nav>
    </main>
  );
}
