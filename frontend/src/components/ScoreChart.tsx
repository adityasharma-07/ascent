import type { ProgressDay } from "../types/api";

const HEIGHT = 120;
const BAR_GAP = 3;

/** One bar per day, height = score. Days with nothing planned show as a short stub. */
export function ScoreChart({ days }: { days: ProgressDay[] }) {
  const width = days.length * 12;
  const barWidth = 12 - BAR_GAP;
  return (
    <svg
      className="score-chart"
      viewBox={`0 0 ${width} ${HEIGHT + 16}`}
      role="img"
      aria-label={`Daily scores for the last ${days.length} days`}
    >
      {days.map((d, i) => {
        const h = d.planned ? Math.max(2, (d.score / 100) * HEIGHT) : 2;
        const isToday = i === days.length - 1;
        return (
          <rect
            key={d.day}
            x={i * 12}
            y={HEIGHT - h}
            width={barWidth}
            height={h}
            className={!d.planned ? "empty" : isToday ? "today" : ""}
          >
            <title>{`${d.day}: ${d.planned ? `score ${d.score}` : "nothing planned"}`}</title>
          </rect>
        );
      })}
      <text x="0" y={HEIGHT + 13} className="chart-label">
        {days[0]?.day.slice(5)}
      </text>
      <text x={width} y={HEIGHT + 13} className="chart-label" textAnchor="end">
        today
      </text>
    </svg>
  );
}
