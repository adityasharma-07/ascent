import { useRef, useState } from "react";
import { api } from "../services/api";

const LABELS: Record<string, string> = {
  blocks: "blocks",
  water_days: "water days",
  reflections: "reflections",
  reviews: "weekly reviews",
  fireflies: "fireflies",
  captures: "inbox items",
  photos: "photos and clips",
};

function describe(counts: Record<string, number>): string {
  const parts = Object.entries(counts)
    .filter(([, n]) => n > 0)
    .map(([key, n]) => `${n} ${LABELS[key] ?? key}`);
  return parts.length ? parts.join(", ") : "nothing";
}

/** Download everything as a zip, or add an earlier download back in. */
export function ArchiveSection() {
  const input = useRef<HTMLInputElement>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function restore(file: File) {
    setBusy(true);
    setMessage(null);
    try {
      const result = await api.restoreArchive(file);
      setMessage(
        `Added ${describe(result.added)}. Left alone ${describe(result.skipped)} that were already here.`,
      );
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Restore failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card stack">
      <h3 className="section-title">Your data</h3>
      <p className="muted small">
        The archive is a zip with your plans, reflections, reviews and every photo and clip.
        Restoring only adds what's missing. It never changes or deletes what's already here.
      </p>
      <div className="row-buttons">
        <a className="button" href={api.archiveUrl()} download>
          Download archive
        </a>
        <button onClick={() => input.current?.click()} disabled={busy}>
          {busy ? "Restoring…" : "Restore from archive"}
        </button>
      </div>
      <input
        ref={input}
        type="file"
        accept=".zip,application/zip"
        hidden
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = "";
          if (file) restore(file);
        }}
      />
      {message && (
        <p className="small" role="status">
          {message}
        </p>
      )}
    </section>
  );
}
