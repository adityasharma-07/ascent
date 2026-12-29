import { useState, type FormEvent } from "react";
import { api } from "../services/api";
import type { Reflection } from "../types/api";

const EMPTY: Reflection = {
  mood: null,
  energy: null,
  best_part: "",
  hardest: "",
  did: "",
  learned: "",
  tomorrow: "",
};

function Scale({
  label,
  value,
  onChange,
}: {
  label: string;
  value: number | null;
  onChange: (value: number | null) => void;
}) {
  return (
    <div className="scale">
      <span className="small">{label}</span>
      <div>
        {[1, 2, 3, 4, 5].map((n) => (
          <button
            type="button"
            key={n}
            className={n === value ? "chosen" : ""}
            onClick={() => onChange(n === value ? null : n)}
            aria-label={`${label} ${n} of 5`}
          >
            {n}
          </button>
        ))}
      </div>
    </div>
  );
}

export function ReflectionForm({
  day,
  saved,
  onSaved,
}: {
  day: string;
  saved: Reflection | null;
  onSaved?: () => void;
}) {
  const [values, setValues] = useState<Reflection>(saved ?? EMPTY);
  const [status, setStatus] = useState<string | null>(saved ? "Saved" : null);
  const set = (changes: Partial<Reflection>) => {
    setValues((v) => ({ ...v, ...changes }));
    setStatus(null);
  };

  async function save(event: FormEvent) {
    event.preventDefault();
    try {
      await api.saveReflection(day, values);
      setStatus("Saved");
      onSaved?.();
    } catch (e) {
      setStatus(e instanceof Error ? e.message : "Couldn't save");
    }
  }

  return (
    <form className="reflection stack" onSubmit={save}>
      <Scale label="Mood" value={values.mood} onChange={(mood) => set({ mood })} />
      <Scale label="Energy" value={values.energy} onChange={(energy) => set({ energy })} />
      {(
        [
          ["best_part", "What felt good?"],
          ["hardest", "What was hard?"],
          ["did", "What did I actually do?"],
          ["learned", "What did I learn?"],
          ["tomorrow", "Tomorrow's next point"],
        ] as const
      ).map(([key, label]) => (
        <label key={key}>
          {label}
          <textarea
            value={values[key] ?? ""}
            onChange={(e) => set({ [key]: e.target.value })}
            rows={2}
          />
        </label>
      ))}
      <div className="row-buttons">
        <button className="primary">Save reflection</button>
        {status && <span className="muted small">{status}</span>}
      </div>
    </form>
  );
}
