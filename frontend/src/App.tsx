import { useEffect, useState } from "react";
import { Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { Fireflies } from "./components/Fireflies";
import { Layout } from "./components/Layout";
import { Forest } from "./components/Forest";
import { ConnectPage } from "./pages/ConnectPage";
import { FirefliesPage } from "./pages/FirefliesPage";
import { JarPage } from "./pages/JarPage";
import { LoginPage } from "./pages/LoginPage";
import { ProgressPage } from "./pages/ProgressPage";
import { SettingsPage } from "./pages/SettingsPage";
import { TodayPage } from "./pages/TodayPage";
import { api, ApiError } from "./services/api";
import { SettingsContext } from "./settingsContext";
import type { Settings, User } from "./types/api";

export default function App() {
  // undefined = still checking the session cookie; null = logged out.
  const [user, setUser] = useState<User | null | undefined>(undefined);
  const [settings, setSettings] = useState<Settings | null>(null);
  const [offline, setOffline] = useState(false);
  // The jar's own fireflies are the point of that page; background ones would blur into them.
  const showBackground = useLocation().pathname !== "/jar";

  useEffect(() => {
    api.me().then(setUser, (e) => {
      // No response at all means no connection, which isn't the same as logged out.
      if (e instanceof ApiError && e.status === 0) setOffline(true);
      else setUser(null);
    });
  }, []);

  useEffect(() => {
    if (!user) return;
    api.settings().then(
      (s) => {
        // Reminders are timed on the server, so it needs to know where this phone is.
        const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
        setSettings(s);
        if (timezone && timezone !== s.timezone) {
          const next = { ...s, timezone };
          setSettings(next);
          api.saveSettings(next).catch(() => undefined);
        }
      },
      () => undefined,
    );
  }, [user]);

  if (offline) {
    return (
      <>
        <Forest />
        <Fireflies />
        <main className="page narrow">
          <h1 className="brand">Ascent</h1>
          <p className="muted">You're offline. Ascent needs a connection to load your plan.</p>
          <button className="primary" onClick={() => window.location.reload()}>
            Try again
          </button>
        </main>
      </>
    );
  }

  if (user === undefined) return <Forest />;

  return (
    <SettingsContext.Provider value={settings}>
      <Forest />
      {showBackground && settings?.ambient_fireflies !== false && <Fireflies />}
      <Routes>
        <Route
          path="/login"
          element={user ? <Navigate to="/" replace /> : <LoginPage onLogin={setUser} />}
        />
        {user ? (
          <Route
            element={
              <Layout>
                <Outlet />
              </Layout>
            }
          >
            <Route path="/" element={<TodayPage />} />
            <Route path="/fireflies" element={<FirefliesPage />} />
            <Route path="/jar" element={<JarPage />} />
            <Route path="/progress" element={<ProgressPage />} />
            <Route path="/connect" element={<ConnectPage />} />
            <Route
              path="/settings"
              element={
                <SettingsPage
                  user={user}
                  settings={settings}
                  onSettings={setSettings}
                  onLogout={() => api.logout().finally(() => setUser(null))}
                />
              }
            />
          </Route>
        ) : (
          <Route path="/" element={<Navigate to="/login" replace />} />
        )}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </SettingsContext.Provider>
  );
}
