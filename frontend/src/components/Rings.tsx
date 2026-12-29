const RINGS = [
  { key: "body", label: "Body", color: "var(--accent)" },
  { key: "mind", label: "Mind", color: "var(--mind)" },
  { key: "life", label: "Life", color: "var(--life)" },
] as const;

type Values = { body: number; mind: number; life: number };

/** The score inside three concentric rings, with each ring's share underneath. */
export function Rings({ score, rings }: { score: number; rings: Values }) {
  return (
    <div className="rings" aria-label={`Score ${score}`}>
      <svg viewBox="0 0 120 120" className="rings-svg">
        {RINGS.map((ring, i) => {
          const r = 54 - i * 10;
          const circumference = 2 * Math.PI * r;
          return (
            <g key={ring.key} transform="rotate(-90 60 60)">
              <circle cx="60" cy="60" r={r} className="ring-track" />
              <circle
                cx="60"
                cy="60"
                r={r}
                stroke={ring.color}
                strokeLinecap="round"
                className="ring-fill"
                strokeDasharray={circumference}
                strokeDashoffset={circumference * (1 - Math.min(rings[ring.key], 1))}
              />
            </g>
          );
        })}
        <text x="60" y="68" textAnchor="middle" className="ring-score">
          {score}
        </text>
      </svg>
      <ul className="ring-legend">
        {RINGS.map((ring) => (
          <li key={ring.key}>
            <span className="dot" style={{ background: ring.color }} />
            <span className="num">{Math.round(rings[ring.key] * 100)}</span>
            <span className="muted">{ring.label}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
