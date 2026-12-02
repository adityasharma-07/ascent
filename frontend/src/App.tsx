import { useEffect, useState } from "react";
import { Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { Fireflies } from "./components/Fireflies";
import { Layout } from "./components/Layout";
import { Treeline } from "./components/Treeline";
import { ConnectPage } from "./pages/ConnectPage";
import { FirefliesPage } from "./pages/FirefliesPage";
import { JarPage } from "./pages/JarPage";
import { LoginPage } from "./pages/LoginPage";
import { ProgressPage } from "./pages/ProgressPage";
import { TodayPage } from "./pages/TodayPage";
import { api, ApiError } from "./services/api";
import type { User } from "./types/api";

export default function App() {
  // undefined = still checking the session cookie; null = logged out.
  const [user, setUser] = useState<User | null | undefined>(undefined);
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

  if (offline) {
    return (
      <>
        <Treeline />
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

  if (user === undefined) return <Treeline />;

  return (
    <>
      <Treeline />
      {showBackground && <Fireflies />}
      <Routes>
        <Route
          path="/login"
          element={user ? <Navigate to="/" replace /> : <LoginPage onLogin={setUser} />}
        />
        {user ? (
          <Route
            element={
              <Layout user={user} onLogout={() => api.logout().finally(() => setUser(null))}>
                <Outlet />
              </Layout>
            }
          >
            <Route path="/" element={<TodayPage />} />
            <Route path="/fireflies" element={<FirefliesPage />} />
            <Route path="/jar" element={<JarPage />} />
            <Route path="/progress" element={<ProgressPage />} />
            <Route path="/connect" element={<ConnectPage />} />
          </Route>
        ) : (
          <Route path="/" element={<Navigate to="/login" replace />} />
        )}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}
