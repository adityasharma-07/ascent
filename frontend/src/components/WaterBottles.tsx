import { useId } from "react";

const BOTTLE_PATH =
  "M14 4 h12 v8 c0 3 6 5 6 12 v54 c0 5 -3 8 -8 8 h-8 c-5 0 -8 -3 -8 -8 v-54 c0 -7 6 -9 6 -12 z";
// The fillable part of the bottle, in the 40x90 viewBox.
const BODY_TOP = 22;
const BODY_BOTTOM = 86;

/** How full each bottle is (0 to 1), filling them in order. */
export function bottleLevels(quarters: number, goalQuarters: number): number[] {
  const bottles = Math.max(1, Math.round(goalQuarters / 4));
  return Array.from({ length: bottles }, (_, i) => Math.min(Math.max(quarters - i * 4, 0), 4) / 4);
}

export function waterLabel(quarters: number, goalQuarters: number): string {
  const bottles = goalQuarters / 4;
  if (quarters >= goalQuarters) return `All ${bottles} bottles done`;
  const whole = Math.floor(quarters / 4);
  const part = ["", "¼", "½", "¾"][quarters % 4];
  const amount = whole === 0 && part ? part : `${whole}${part}`;
  return `${amount} of ${bottles} bottles`;
}

function Bottle({ level }: { level: number }) {
  const clip = useId();
  const height = (BODY_BOTTOM - BODY_TOP) * level;
  return (
    <svg viewBox="0 0 40 90" className="bottle" aria-hidden="true">
      <clipPath id={clip}>
        <path d={BOTTLE_PATH} />
      </clipPath>
      <rect
        x="0"
        y={BODY_BOTTOM - height}
        width="40"
        height={height}
        className="bottle-water"
        clipPath={`url(#${clip})`}
      />
      <path d={BOTTLE_PATH} className="bottle-glass" />
    </svg>
  );
}

export function WaterBottles({
  quarters,
  goalQuarters,
  onAdd,
  onUndo,
}: {
  quarters: number;
  goalQuarters: number;
  onAdd: () => void;
  onUndo: () => void;
}) {
  const done = quarters >= goalQuarters;
  return (
    <div className="water">
      <div className="bottles" aria-hidden="true">
        {bottleLevels(quarters, goalQuarters).map((level, i) => (
          <Bottle key={i} level={level} />
        ))}
      </div>
      <div className="water-text">
        <div>{waterLabel(quarters, goalQuarters)}</div>
        <button className="link small" onClick={onUndo} disabled={quarters === 0}>
          Undo last
        </button>
      </div>
      <button
        className="water-add"
        onClick={onAdd}
        disabled={done}
        aria-label="Log a quarter bottle of water"
      >
        +¼
      </button>
    </div>
  );
}
