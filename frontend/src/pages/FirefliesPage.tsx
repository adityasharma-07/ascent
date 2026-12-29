import { useEffect, useMemo, useState } from "react";
import { FireflyCard } from "../components/FireflyCard";
import { FireflyComposer } from "../components/FireflyComposer";
import { api } from "../services/api";
import type { Firefly } from "../types/api";

const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

function monthKey(day: string) {
  const [year, month] = day.split("-").map(Number);
  return `${MONTHS[month - 1]} ${year}`;
}

export function FirefliesPage() {
  const [fireflies, setFireflies] = useState<Firefly[] | null>(null);
  const [favoritesOnly, setFavoritesOnly] = useState(false);
  const [showArchived, setShowArchived] = useState(false);
  const [search, setSearch] = useState("");
  const [year, setYear] = useState(0);
  const [month, setMonth] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Typing waits a moment so each keystroke isn't its own request.
    const timer = setTimeout(
      () =>
        api
          .fireflies({
            favorites: favoritesOnly,
            archived: showArchived,
            q: search.trim() || undefined,
            year: year || undefined,
            month: month || undefined,
          })
          .then(setFireflies, (e: Error) => setError(e.message)),
      search ? 250 : 0,
    );
    return () => clearTimeout(timer);
  }, [favoritesOnly, showArchived, search, year, month]);

  const replace = (updated: Firefly) =>
    setFireflies(
      (list) =>
        list
          ?.map((f) => (f.id === updated.id ? updated : f))
          .filter((f) => showArchived || !f.is_archived)
          .filter((f) => !favoritesOnly || f.is_favorite) ?? null,
    );

  const years = useMemo(() => {
    const now = new Date().getFullYear();
    return Array.from({ length: 6 }, (_, i) => now - i);
  }, []);

  const groups = useMemo(() => {
    const out: { label: string; items: Firefly[] }[] = [];
    for (const f of fireflies ?? []) {
      const label = monthKey(f.day);
      const last = out[out.length - 1];
      if (last?.label === label) last.items.push(f);
      else out.push({ label, items: [f] });
    }
    return out;
  }, [fireflies]);

  return (
    <>
      <h2 className="page-title">Fireflies</h2>
      <p className="muted intro">Save the moments worth keeping. The jar brings them back later.</p>
      <FireflyComposer onSaved={(f) => setFireflies((list) => [f, ...(list ?? [])])} />

      <div className="filters">
        <input
          type="search"
          placeholder="Search titles and captions"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          aria-label="Search fireflies"
        />
        <select value={year} onChange={(e) => setYear(Number(e.target.value))} aria-label="Year">
          <option value={0}>Any year</option>
          {years.map((y) => (
            <option key={y}>{y}</option>
          ))}
        </select>
        <select value={month} onChange={(e) => setMonth(Number(e.target.value))} aria-label="Month">
          <option value={0}>Any month</option>
          {MONTHS.map((m, i) => (
            <option key={m} value={i + 1}>
              {m}
            </option>
          ))}
        </select>
        <label className="inline">
          <input
            type="checkbox"
            checked={favoritesOnly}
            onChange={(e) => setFavoritesOnly(e.target.checked)}
          />
          Favorites
        </label>
        <label className="inline">
          <input
            type="checkbox"
            checked={showArchived}
            onChange={(e) => setShowArchived(e.target.checked)}
          />
          Archived
        </label>
      </div>

      {error && <p className="error">{error}</p>}
      {fireflies?.length === 0 && <p className="muted empty">Nothing here.</p>}
      {groups.map((group) => (
        <section key={group.label}>
          <h3 className="month-head">{group.label}</h3>
          <div className="firefly-grid">
            {group.items.map((firefly) => (
              <FireflyCard
                key={firefly.id}
                firefly={firefly}
                onChange={replace}
                onDelete={(id) => setFireflies((list) => list?.filter((f) => f.id !== id) ?? null)}
              />
            ))}
          </div>
        </section>
      ))}
    </>
  );
}
