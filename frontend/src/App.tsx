import { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { Fireflies } from "./components/Fireflies";
import { LoginPage } from "./pages/LoginPage";
import { api } from "./services/api";
import type { User } from "./types/api";

export default function App() {
  // undefined = still checking the session cookie; null = logged out.
  const [user, setUser] = useState<User | null | undefined>(undefined);

  useEffect(() => {
    api.me().then(setUser, () => setUser(null));
  }, []);

  if (user === undefined) return <Fireflies />;

  return (
    <>
      <Fireflies />
      <Routes>
        <Route
          path="/login"
          element={user ? <Navigate to="/" replace /> : <LoginPage onLogin={setUser} />}
        />
        <Route
          path="/"
          element={
            user ? (
              <main className="page">
                <h1 className="brand">Ascent</h1>
                <p className="muted">Logged in as {user.display_name}.</p>
                <button className="link" onClick={() => api.logout().finally(() => setUser(null))}>
                  Log out
                </button>
              </main>
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}
