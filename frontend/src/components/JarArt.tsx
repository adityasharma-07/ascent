import { useMemo } from "react";

// Glass interior, in the SVG's 200x260 coordinate space.
const INSIDE = { left: 42, right: 158, top: 78, bottom: 238 };
const MAX_DOTS = 40;

/** A jar with one glowing dot per saved firefly. */
export function JarArt({ count }: { count: number }) {
  const dots = useMemo(
    () =>
      Array.from({ length: Math.min(count, MAX_DOTS) }, (_, i) => {
        const r = (n: number) => (((Math.sin(i * 91.7 + n * 47.3) * 10000) % 1) + 1) % 1;
        return {
          x: INSIDE.left + 8 + r(1) * (INSIDE.right - INSIDE.left - 16),
          y: INSIDE.top + 8 + r(2) * (INSIDE.bottom - INSIDE.top - 16),
          delay: `${-r(3) * 3.5}s`,
        };
      }),
    [count],
  );

  return (
    <svg
      className="jar"
      viewBox="0 0 200 260"
      role="img"
      aria-label={`${count} fireflies in the jar`}
    >
      <rect x="62" y="22" width="76" height="22" className="jar-lid" />
      <path
        d="M70 44 h60 v18 c26 8 36 22 36 46 v116 c0 14 -10 22 -24 22 h-84 c-14 0 -24 -8 -24 -22 v-116 c0 -24 10 -38 36 -46 z"
        className="jar-glass"
      />
      {dots.map((dot, i) => (
        <circle
          key={i}
          cx={dot.x}
          cy={dot.y}
          r="4"
          className="jar-dot"
          style={{ animationDelay: dot.delay }}
        />
      ))}
    </svg>
  );
}
