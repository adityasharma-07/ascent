import { useCallback, useEffect, useState } from "react";
import { api } from "../services/api";
import type { TimerInfo } from "../types/api";

const LABELS = { nap: "Nap", shower: "Shower", scroll: "Scroll" } as const;

function format(ms: number): string {
  const total = Math.max(0, Math.ceil(ms / 1000));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

/** The running nap, shower or scroll window, counting down to its end. */
export function TimerBanner({ refreshKey }: { refreshKey: number }) {
  const [timer, setTimer] = useState<TimerInfo | null>(null);
  const [now, setNow] = useState(Date.now());

  const load = useCallback(() => {
    api.timers().then(
      (list) => setTimer(list[0] ?? null),
      () => undefined,
    );
  }, []);

  useEffect(load, [load, refreshKey]);
  useEffect(() => {
    const tick = setInterval(() => setNow(Date.now()), 1000);
    const poll = setInterval(load, 30000);
    return () => {
      clearInterval(tick);
      clearInterval(poll);
    };
  }, [load]);

  if (!timer) return null;
  const remaining = new Date(timer.ends_at).getTime() - now;
  const ended = remaining <= 0;

  return (
    <div className={`card timer ${ended ? "ended" : ""}`} role="status">
      <div>
        <div className="eyebrow">{LABELS[timer.kind]}</div>
        <div className="timer-clock num">{ended ? "Time's up" : format(remaining)}</div>
      </div>
      <button
        onClick={async () => {
          await api.dismissTimer(timer.id);
          setTimer(null);
        }}
      >
        {ended ? "Done" : "Stop"}
      </button>
    </div>
  );
}
