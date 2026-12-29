import { useEffect, useState } from "react";
import { FireflyCard } from "../components/FireflyCard";
import { FireflyComposer } from "../components/FireflyComposer";
import { api } from "../services/api";
import type { Firefly } from "../types/api";

export function FirefliesPage() {
  const [fireflies, setFireflies] = useState<Firefly[] | null>(null);
  const [favoritesOnly, setFavoritesOnly] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.fireflies(favoritesOnly).then(setFireflies, (e: Error) => setError(e.message));
  }, [favoritesOnly]);

  const replace = (updated: Firefly) =>
    setFireflies(
      (list) =>
        list
          ?.map((f) => (f.id === updated.id ? updated : f))
          .filter((f) => !favoritesOnly || f.is_favorite) ?? null,
    );

  return (
    <>
      <h2 className="page-title">Fireflies</h2>
      <p className="muted intro">Save the moments worth keeping. The jar brings them back later.</p>
      <FireflyComposer onSaved={(f) => setFireflies((list) => [f, ...(list ?? [])])} />

      <div className="toolbar">
        <label className="inline">
          <input
            type="checkbox"
            checked={favoritesOnly}
            onChange={(e) => setFavoritesOnly(e.target.checked)}
          />
          Favorites only
        </label>
      </div>

      {error && <p className="error">{error}</p>}
      {fireflies?.length === 0 && <p className="muted empty">Nothing saved yet.</p>}
      <div className="firefly-grid">
        {fireflies?.map((firefly) => (
          <FireflyCard
            key={firefly.id}
            firefly={firefly}
            onChange={replace}
            onDelete={(id) => setFireflies((list) => list?.filter((f) => f.id !== id) ?? null)}
          />
        ))}
      </div>
    </>
  );
}
