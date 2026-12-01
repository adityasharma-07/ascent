import { useEffect, useState } from "react";
import { Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { Fireflies } from "./components/Fireflies";
import { Layout } from "./components/Layout";
import { ConnectPage } from "./pages/ConnectPage";
import { FirefliesPage } from "./pages/FirefliesPage";
import { JarPage } from "./pages/JarPage";
import { LoginPage } from "./pages/LoginPage";
import { TodayPage } from "./pages/TodayPage";
import { api } from "./services/api";
import type { User } from "./types/api";

export default function App() {
  // undefined = still checking the session cookie; null = logged out.
  const [user, setUser] = useState<User | null | undefined>(undefined);
  // The jar's own fireflies are the point of that page; background ones would blur into them.
  const showBackground = useLocation().pathname !== "/jar";

  useEffect(() => {
    api.me().then(setUser, () => setUser(null));
  }, []);

  if (user === undefined) return showBackground ? <Fireflies /> : null;

  return (
    <>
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
