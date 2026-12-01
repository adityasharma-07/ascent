import { useState, type FormEvent } from "react";
import { api } from "../services/api";
import type { Category } from "../types/api";
import { parseClock } from "../utils/time";

const CATEGORIES: Category[] = [
  "school",
  "work",
  "career",
  "gym",
  "health",
  "nutrition",
  "rest",
  "social",
  "life",
  "admin",
  "travel",
  "other",
];

export function AddBlockForm({ day, onAdded }: { day: string; onAdded: () => void }) {
  const [title, setTitle] = useState("");
  const [start, setStart] = useState("09:00");
  const [end, setEnd] = useState("09:30");
  const [category, setCategory] = useState<Category>("other");
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const startMin = parseClock(start);
    let endMin = parseClock(end);
    if (startMin === null || endMin === null) return setError("Times must be HH:MM");
    if (endMin <= startMin) endMin += 1440; // runs past midnight
    try {
      await api.createBlock({ day, title, category, start_min: startMin, end_min: endMin });
      setTitle("");
      setError(null);
      onAdded();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't add the block");
    }
  }

  return (
    <form className="card add-block" onSubmit={submit}>
      <input
        placeholder="Add a block…"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        required
      />
      <input
        type="time"
        value={start}
        onChange={(e) => setStart(e.target.value)}
        aria-label="Start"
      />
      <input type="time" value={end} onChange={(e) => setEnd(e.target.value)} aria-label="End" />
      <select value={category} onChange={(e) => setCategory(e.target.value as Category)}>
        {CATEGORIES.map((c) => (
          <option key={c}>{c}</option>
        ))}
      </select>
      <button className="primary">Add</button>
      {error && <p className="error small">{error}</p>}
    </form>
  );
}
