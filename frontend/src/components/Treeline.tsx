import { useMemo } from "react";

const WIDTH = 1200;
const HEIGHT = 240;

// Seeded so the forest is the same on every render and every visit.
function seeded(seed: number) {
  let s = seed;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

/** A pine: three stacked triangles on a trunk, standing on the bottom edge. */
function Pine({ x, height }: { x: number; height: number }) {
  const trunk = height * 0.12;
  const width = height * 0.55;
  const tiers = [0, 1, 2].map((i) => {
    const top = HEIGHT - height + i * height * 0.22;
    const bottom = HEIGHT - trunk - (2 - i) * height * 0.18;
    const half = width * (0.3 + i * 0.12);
    return `${x},${top} ${x + half},${bottom} ${x - half},${bottom}`;
  });
  return (
    <>
      <rect x={x - height * 0.03} y={HEIGHT - trunk} width={height * 0.06} height={trunk} />
      {tiers.map((points) => (
        <polygon key={points} points={points} />
      ))}
    </>
  );
}

function trees(count: number, minHeight: number, maxHeight: number, seed: number) {
  const random = seeded(seed);
  const gap = WIDTH / count;
  return Array.from({ length: count }, (_, i) => ({
    x: gap * i + gap * random(),
    height: minHeight + (maxHeight - minHeight) * random(),
  }));
}

/** A faint forest along the bottom of the screen: far trees, mist, near trees. */
export function Treeline() {
  const far = useMemo(() => trees(30, 60, 130, 7), []);
  const near = useMemo(() => trees(13, 110, 220, 11), []);
  return (
    <svg
      className="treeline"
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      preserveAspectRatio="xMidYMax slice"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="treeline-mist" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#3f7d56" stopOpacity="0" />
          <stop offset="1" stopColor="#3f7d56" stopOpacity="0.18" />
        </linearGradient>
      </defs>
      <g className="treeline-far">
        {far.map((tree, i) => (
          <Pine key={i} {...tree} />
        ))}
      </g>
      <rect width={WIDTH} height={HEIGHT} fill="url(#treeline-mist)" />
      <g className="treeline-near">
        {near.map((tree, i) => (
          <Pine key={i} {...tree} />
        ))}
      </g>
    </svg>
  );
}
