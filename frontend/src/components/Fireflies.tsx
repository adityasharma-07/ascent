import { useMemo } from "react";

/** Background fireflies in two depths: small sharp ones far away, big soft ones near.
 *  CSS-only; hidden under prefers-reduced-motion. */
export function Fireflies({ count = 26 }: { count?: number }) {
  const flies = useMemo(
    () =>
      Array.from({ length: count }, (_, i) => {
        // Seeded from the index so positions are stable across renders.
        const r = (n: number) => (((Math.sin(i * 12.9898 + n * 78.233) * 43758.5453) % 1) + 1) % 1;
        const near = i % 4 === 0;
        return {
          near,
          left: `${r(1) * 100}%`,
          top: `${12 + r(2) * 84}%`,
          size: near ? 14 + r(3) * 14 : 2.5 + r(3) * 3,
          delay: `${-r(4) * 14}s`,
          duration: `${(near ? 16 : 8) + r(5) * 12}s`,
        };
      }),
    [count],
  );
  return (
    <div className="fireflies" aria-hidden="true">
      {flies.map((f, i) => (
        <span
          key={i}
          className={f.near ? "near" : undefined}
          style={{
            left: f.left,
            top: f.top,
            width: f.size,
            height: f.size,
            animationDelay: `${f.delay}, ${f.delay}`,
            animationDuration: `${f.duration}, ${f.near ? 6 : 3.5}s`,
          }}
        />
      ))}
    </div>
  );
}
