import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FireflyCard } from "../components/FireflyCard";
import { JarArt } from "../components/JarArt";
import { api } from "../services/api";
import type { Firefly } from "../types/api";
import { planDay } from "../utils/time";

// How many recent pulls the server is asked to skip.
const RECENT_LIMIT = 5;

export function JarPage() {
  const [count, setCount] = useState<number | null>(null);
  const [pulled, setPulled] = useState<Firefly | null>(null);
  const [recent, setRecent] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [today, setToday] = useState<Firefly[]>([]);

  useEffect(() => {
    api.fireflies().then(
      (all) => setCount(all.length),
      (e: Error) => setError(e.message),
    );
    api.onThisDay(planDay()).then(setToday, () => undefined);
  }, []);

  async function pull() {
    try {
      const firefly = await api.pullFromJar(recent);
      if (!firefly) return setCount(0);
      setPulled(firefly);
      setRecent((ids) => [...ids, firefly.id].slice(-RECENT_LIMIT));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't open the jar");
    }
  }

  if (count === null) return error ? <p className="error">{error}</p> : null;

  return (
    <section className="jar-page">
      <h2 className="page-title">Jar</h2>
      <JarArt count={count} />
      {count === 0 ? (
        <p className="muted">
          The jar is empty. <Link to="/fireflies">Save a firefly</Link> and it will show up here.
        </p>
      ) : (
        <>
          <p className="muted">
            <span className="num">{count}</span> firefl{count === 1 ? "y" : "ies"} inside.
          </p>
          <button className="primary" onClick={pull}>
            {pulled ? "Pull another" : "Open the jar"}
          </button>
        </>
      )}
      {error && <p className="error">{error}</p>}
      {today.length > 0 && (
        <div className="on-this-day">
          <h3 className="section-title">On this day</h3>
          {today.map((f) => (
            <FireflyCard key={f.id} firefly={f} onChange={() => undefined} />
          ))}
        </div>
      )}
      {pulled && (
        <div className="pulled">
          <FireflyCard key={pulled.id} firefly={pulled} onChange={setPulled} />
        </div>
      )}
    </section>
  );
}
