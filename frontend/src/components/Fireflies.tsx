import { useMemo } from "react";

/** Background fireflies. CSS-only; hidden under prefers-reduced-motion. */
export function Fireflies({ count = 24 }: { count?: number }) {
  const flies = useMemo(
    () =>
      Array.from({ length: count }, (_, i) => {
        // Seeded from the index so positions are stable across renders.
        const r = (n: number) => (((Math.sin(i * 12.9898 + n * 78.233) * 43758.5453) % 1) + 1) % 1;
        return {
          left: `${r(1) * 100}%`,
          top: `${r(2) * 100}%`,
          size: 3 + r(3) * 4,
          delay: `${-r(4) * 12}s`,
          duration: `${8 + r(5) * 10}s`,
        };
      }),
    [count],
  );
  return (
    <div className="fireflies" aria-hidden="true">
      {flies.map((f, i) => (
        <span
          key={i}
          style={{
            left: f.left,
            top: f.top,
            width: f.size,
            height: f.size,
            animationDelay: `${f.delay}, ${f.delay}`,
            animationDuration: `${f.duration}, 3.5s`,
          }}
        />
      ))}
    </div>
  );
}
