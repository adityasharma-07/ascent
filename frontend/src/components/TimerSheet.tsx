import { useState } from "react";
import { api } from "../services/api";
import type { TimerInfo } from "../types/api";
import { Sheet } from "./Sheet";

const COPY: Record<TimerInfo["kind"], { title: string; line: string; start: number; max: number }> =
  {
    nap: {
      title: "Nap",
      line: "A nap is data, not a sin. A napped day is a normal day.",
      start: 25,
      max: 90,
    },
    shower: {
      title: "Shower",
      line: "Warm water, then clean clothes. The timer is there so it doesn't swallow the hour.",
      start: 10,
      max: 30,
    },
    scroll: {
      title: "Scroll on purpose",
      line: "Choose the time first. When it ends, you'll get a nudge to put it down.",
      start: 15,
      max: 60,
    },
  };

export function TimerSheet({
  kind,
  onClose,
  onStarted,
}: {
  kind: TimerInfo["kind"];
  onClose: () => void;
  onStarted: () => void;
}) {
  const copy = COPY[kind];
  const [minutes, setMinutes] = useState(copy.start);
  const [error, setError] = useState<string | null>(null);

  async function start() {
    try {
      await api.startTimer(kind, minutes);
      onStarted();
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't start the timer");
    }
  }

  return (
    <Sheet title={copy.title} onClose={onClose}>
      <div className="stack">
        <p className="muted">{copy.line}</p>
        <div className="stepper">
          <button onClick={() => setMinutes((m) => Math.max(5, m - 5))} aria-label="Less time">
            −
          </button>
          <span className="num">{minutes} min</span>
          <button
            onClick={() => setMinutes((m) => Math.min(copy.max, m + 5))}
            aria-label="More time"
          >
            +
          </button>
        </div>
        {error && <p className="error small">{error}</p>}
        <button className="primary" onClick={start}>
          Start
        </button>
        <p className="muted small">
          With notifications on, you'll get an alert when it ends even if Ascent is closed.
        </p>
      </div>
    </Sheet>
  );
}
