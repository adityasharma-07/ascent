import { useState, type FormEvent } from "react";
import { api } from "../services/api";
import type { Block, Category } from "../types/api";
import { CATEGORIES } from "../utils/categories";
import { blockMinutes, toClockInput } from "../utils/time";

export function EditBlockForm({
  block,
  onSaved,
  onCancel,
}: {
  block: Block;
  onSaved: () => void;
  onCancel: () => void;
}) {
  const [title, setTitle] = useState(block.title);
  const [start, setStart] = useState(toClockInput(block.start_min));
  const [end, setEnd] = useState(toClockInput(block.end_min));
  const [category, setCategory] = useState<Category>(block.category);
  const [notes, setNotes] = useState(block.notes ?? "");
  const [optional, setOptional] = useState(block.is_optional);
  const [error, setError] = useState<string | null>(null);

  async function save(event: FormEvent) {
    event.preventDefault();
    const minutes = blockMinutes(start, end);
    if (!minutes) return setError("Times must be HH:MM");
    try {
      await api.updateBlock(block.id, {
        title,
        category,
        notes: notes.trim() || null,
        is_optional: optional,
        ...minutes,
      });
      onSaved();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't save");
    }
  }

  return (
    <form className="edit-block" onSubmit={save}>
      <input value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={200} />
      <div className="composer-row">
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
      </div>
      <textarea
        placeholder="Notes"
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        rows={2}
      />
      <label className="inline small">
        <input type="checkbox" checked={optional} onChange={(e) => setOptional(e.target.checked)} />
        If time allows
      </label>
      {error && <p className="error small">{error}</p>}
      <div className="row-buttons">
        <button className="primary">Save</button>
        <button type="button" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  );
}
