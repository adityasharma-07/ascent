import { useMemo } from "react";

const W = 1200;
const H = 800;

// Seeded so the forest is the same on every render and every visit.
function seeded(seed: number) {
  let s = seed;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

type Trunk = { x: number; w: number; lean: number };

function makeTrunks(seed: number, count: number, minW: number, maxW: number): Trunk[] {
  const rand = seeded(seed);
  return Array.from({ length: count }, (_, i) => ({
    x: ((i + rand() * 0.8) / count) * W,
    w: minW + rand() * (maxW - minW),
    lean: (rand() - 0.5) * 14,
  }));
}

function TrunkShape({ t }: { t: Trunk }) {
  const top = t.w * 0.7;
  const points = `${t.x - top / 2 + t.lean},-20 ${t.x + top / 2 + t.lean},-20 ${t.x + t.w / 2},${H + 20} ${t.x - t.w / 2},${H + 20}`;
  return <polygon points={points} />;
}

/** The night forest behind every screen: layered trunks, a canopy, a lit floor. */
export function Forest() {
  const far = useMemo(() => makeTrunks(11, 30, 10, 22), []);
  const mid = useMemo(() => makeTrunks(23, 15, 22, 40), []);
  const near = useMemo(() => makeTrunks(37, 6, 34, 60), []);
  const canopy = useMemo(() => {
    const rand = seeded(5);
    return Array.from({ length: 22 }, () => ({
      cx: rand() * W,
      cy: -10 + rand() * 90,
      rx: 70 + rand() * 120,
      ry: 30 + rand() * 60,
    }));
  }, []);
  const ferns = useMemo(() => {
    const rand = seeded(91);
    return Array.from({ length: 14 }, () => ({
      cx: rand() * W,
      cy: H - 10 + rand() * 30,
      rx: 40 + rand() * 90,
      ry: 18 + rand() * 30,
    }));
  }, []);

  return (
    <svg
      className="forest"
      viewBox={`0 0 ${W} ${H}`}
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
    >
      <defs>
        <filter id="forest-soft" x="-20%" y="-5%" width="140%" height="110%">
          <feGaussianBlur stdDeviation="5" />
        </filter>
        <filter id="forest-haze" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="22" />
        </filter>
        <radialGradient id="forest-floor" cx="50%" cy="100%" r="60%">
          <stop offset="0" stopColor="#58a35a" stopOpacity="0.5" />
          <stop offset="1" stopColor="#58a35a" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="forest-rim" x1="0" x2="1">
          <stop offset="0" stopColor="#7fd08a" stopOpacity="0.16" />
          <stop offset="0.5" stopColor="#7fd08a" stopOpacity="0" />
        </linearGradient>
      </defs>
      <g fill="#1d4a3a" opacity="0.4" filter="url(#forest-soft)">
        {far.map((t, i) => (
          <TrunkShape key={i} t={t} />
        ))}
      </g>
      <g className="forest-mist">
        <ellipse
          cx="300"
          cy="520"
          rx="420"
          ry="70"
          fill="#3d7a6a"
          opacity="0.18"
          filter="url(#forest-haze)"
        />
        <ellipse
          cx="900"
          cy="600"
          rx="460"
          ry="80"
          fill="#3d7a6a"
          opacity="0.16"
          filter="url(#forest-haze)"
        />
      </g>
      <g fill="#0a1f19" opacity="0.88">
        {mid.map((t, i) => (
          <TrunkShape key={i} t={t} />
        ))}
      </g>
      <g stroke="#0a1f19" strokeLinecap="round" fill="none" opacity="0.8">
        {mid.slice(0, 9).map((t, i) => (
          <path
            key={i}
            d={`M ${t.x} ${180 + i * 40} q ${i % 2 ? 60 : -60} -50 ${i % 2 ? 130 : -130} -60`}
            strokeWidth={t.w * 0.22}
          />
        ))}
      </g>
      <g fill="url(#forest-rim)">
        {mid.map((t, i) => (
          <rect key={i} x={t.x - t.w / 2} y={0} width={t.w * 0.35} height={H} opacity="0.5" />
        ))}
      </g>
      <g fill="#030a07" opacity="0.92">
        {near.map((t, i) => (
          <TrunkShape key={i} t={t} />
        ))}
      </g>
      <g fill="#04100a" opacity="0.95">
        {canopy.map((c, i) => (
          <ellipse key={i} {...c} />
        ))}
      </g>
      <g fill="#6fbf6d" opacity="0.16" filter="url(#forest-soft)">
        {canopy.slice(0, 9).map((c, i) => (
          <ellipse key={i} cx={c.cx} cy={c.cy + c.ry * 0.9} rx={c.rx * 0.7} ry={c.ry * 0.25} />
        ))}
      </g>
      <ellipse cx="600" cy={H} rx="700" ry="150" fill="url(#forest-floor)" />
      <g fill="#04100a">
        {ferns.map((f, i) => (
          <ellipse key={i} {...f} />
        ))}
      </g>
    </svg>
  );
}
