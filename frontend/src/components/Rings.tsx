const RINGS = [
  { key: "body", label: "Body", color: "var(--accent)" },
  { key: "mind", label: "Mind", color: "var(--mind)" },
  { key: "life", label: "Life", color: "var(--life)" },
] as const;

export function Rings({
  score,
  rings,
}: {
  score: number;
  rings: { body: number; mind: number; life: number };
}) {
  return (
    <div className="rings" aria-label={`Score ${score}`}>
      <svg viewBox="0 0 120 120" width="120" height="120">
        {RINGS.map((ring, i) => {
          const r = 52 - i * 12;
          const circumference = 2 * Math.PI * r;
          return (
            <g key={ring.key} transform="rotate(-90 60 60)">
              <circle cx="60" cy="60" r={r} className="ring-track" />
              <circle
                cx="60"
                cy="60"
                r={r}
                stroke={ring.color}
                className="ring-fill"
                strokeDasharray={circumference}
                strokeDashoffset={circumference * (1 - rings[ring.key])}
              />
            </g>
          );
        })}
        <text x="60" y="66" textAnchor="middle" className="ring-score">
          {score}
        </text>
      </svg>
      <ul className="ring-legend">
        {RINGS.map((ring) => (
          <li key={ring.key}>
            <span className="dot" style={{ background: ring.color }} />
            {ring.label} <span className="num">{Math.round(rings[ring.key] * 100)}%</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
