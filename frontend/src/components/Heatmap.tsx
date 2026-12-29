import type { ProgressDay } from "../types/api";

/** Score to a 0-4 shade; nothing planned stays empty. */
export function shade(day: ProgressDay): number {
  if (!day.planned) return 0;
  if (day.score >= 80) return 4;
  if (day.score >= 60) return 3;
  if (day.score >= 40) return 2;
  return 1;
}

/** Thirty days as a grid of squares, Monday to Sunday. Tap one to replay that day. */
export function Heatmap({ days, onOpen }: { days: ProgressDay[]; onOpen: (day: string) => void }) {
  // Pad the first week so columns line up with weekdays (Monday = 0).
  const lead = (new Date(`${days[0].day}T12:00:00`).getDay() + 6) % 7;
  const cells: (ProgressDay | null)[] = [...Array<null>(lead).fill(null), ...days];
  return (
    <div className="heatmap" role="grid" aria-label="Daily scores">
      {["M", "T", "W", "T", "F", "S", "S"].map((d, i) => (
        <span key={i} className="heat-label muted small">
          {d}
        </span>
      ))}
      {cells.map((d, i) =>
        d ? (
          <button
            key={d.day}
            className={`heat heat-${shade(d)}`}
            onClick={() => onOpen(d.day)}
            aria-label={`${d.day}: ${d.planned ? `score ${d.score}` : "nothing planned"}`}
            title={d.day}
          />
        ) : (
          <span key={`pad-${i}`} />
        ),
      )}
    </div>
  );
}
