import { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { Fireflies } from "./components/Fireflies";
import { LoginPage } from "./pages/LoginPage";
import { TodayPage } from "./pages/TodayPage";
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
              <TodayPage user={user} onLogout={() => api.logout().finally(() => setUser(null))} />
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
