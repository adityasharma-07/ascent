import { useEffect, useState } from "react";
import { api } from "../services/api";
import type { JournalEntry } from "../types/api";

const LABELS = [
  ["best_part", "Felt good"],
  ["hardest", "Was hard"],
  ["did", "Did"],
  ["learned", "Learned"],
  ["tomorrow", "Next"],
] as const;

function download(name: string, text: string) {
  const url = URL.createObjectURL(new Blob([text], { type: "text/markdown" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}

export function toMarkdown(entries: JournalEntry[]): string {
  return entries
    .map((e) => {
      const lines = LABELS.filter(([k]) => e[k]).map(([k, label]) => `**${label}:** ${e[k]}`);
      const meta = [e.mood && `mood ${e.mood}/5`, e.energy && `energy ${e.energy}/5`]
        .filter(Boolean)
        .join(", ");
      return [`## ${e.day}`, meta, ...lines].filter(Boolean).join("\n\n");
    })
    .join("\n\n");
}

export function Journal() {
  const [entries, setEntries] = useState<JournalEntry[] | null>(null);
  const [search, setSearch] = useState("");

  useEffect(() => {
    const timer = setTimeout(
      () => api.journal(search.trim()).then(setEntries, () => setEntries([])),
      search ? 250 : 0,
    );
    return () => clearTimeout(timer);
  }, [search]);

  return (
    <div className="card stack">
      <h3 className="section-title">Journal</h3>
      <input
        type="search"
        placeholder="Search your reflections"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        aria-label="Search journal"
      />
      {entries?.length === 0 && <p className="muted small">No entries yet.</p>}
      <ul className="journal">
        {entries?.map((e) => (
          <li key={e.day}>
            <div className="num muted small">{e.day}</div>
            {LABELS.filter(([k]) => e[k]).map(([k, label]) => (
              <p key={k}>
                <strong>{label}.</strong> {e[k]}
              </p>
            ))}
          </li>
        ))}
      </ul>
      {!!entries?.length && (
        <button
          className="link small"
          onClick={() => download("ascent-journal.md", toMarkdown(entries))}
        >
          Export as Markdown
        </button>
      )}
    </div>
  );
}
