import { useRef, useState } from "react";
import { api } from "../services/api";
import type { Block } from "../types/api";
import { shrinkImage } from "../utils/images";
import { minutesIntoPlanDay } from "../utils/time";
import { CameraCapture } from "./CameraCapture";
import { Sheet } from "./Sheet";

const STEPS = [
  ["Drink water", "A full glass. First thing."],
  ["Light and bathroom", "Open the blinds, splash your face."],
  ["Leave the bedroom", "The loophole closes when you're out of the room."],
] as const;

/** Rounded up to a multiple of five. */
const up5 = (n: number) => Math.ceil(n / 5) * 5;

/** A short guided start to the day, ending with a photo that finishes the wake block. */
export function WakeFlow({
  day,
  blocks,
  wakeMin,
  onClose,
  onChange,
}: {
  day: string;
  blocks: Block[];
  wakeMin: number;
  onClose: () => void;
  onChange: () => void;
}) {
  const [checked, setChecked] = useState<Set<number>>(new Set());
  const [camera, setCamera] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [shifted, setShifted] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  const nowMin = minutesIntoPlanDay();
  const late = nowMin > wakeMin + 90;
  const nextPlanned = blocks.find((b) => b.state === "planned" && !/^wake/i.test(b.title));

  async function rebuild() {
    if (!nextPlanned) return;
    const delta = up5(nowMin) - nextPlanned.start_min;
    if (delta > 0) await api.shiftDay(day, delta, nextPlanned.start_min);
    setShifted(true);
    onChange();
  }

  async function complete(photo: Blob) {
    setCamera(false);
    try {
      let block = blocks.find((b) => /^wake/i.test(b.title) && b.state !== "done");
      if (!block) {
        block = await api.createBlock({
          day,
          title: "Wake up",
          category: "rest",
          start_min: nowMin,
          end_min: nowMin + 15,
        });
      }
      await api.completeBlock(block.id, photo);
      localStorage.setItem(`ascent.wake.${day}`, "1");
      onChange();
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't save the photo");
    }
  }

  return (
    <Sheet title="You're up." onClose={onClose}>
      <div className="stack">
        {late && (
          <div className="card stack">
            <strong>Okay. Rebuild the day?</strong>
            <p className="muted small">
              A late start is just a start. This moves what's left of today so it begins around now.
            </p>
            <button onClick={rebuild} disabled={shifted || !nextPlanned}>
              {shifted ? "Moved" : "Move the rest of today"}
            </button>
          </div>
        )}
        {STEPS.map(([title, detail], i) => (
          <button
            key={title}
            className={`step ${checked.has(i) ? "checked" : ""}`}
            onClick={() =>
              setChecked((set) => {
                const next = new Set(set);
                if (!next.delete(i)) next.add(i);
                return next;
              })
            }
          >
            <span className="step-mark">{checked.has(i) ? "✓" : ""}</span>
            <span>
              <strong>{title}</strong>
              <span className="muted small step-detail">{detail}</span>
            </span>
          </button>
        ))}
        {error && <p className="error small">{error}</p>}
        <button className="primary" onClick={() => setCamera(true)}>
          Proof photo
        </button>
        <p className="muted small">The first frame of today's playback.</p>
      </div>
      <input
        ref={fileInput}
        type="file"
        accept="image/*"
        hidden
        onChange={async (e) => {
          const photo = e.target.files?.[0];
          e.target.value = "";
          if (photo) complete(await shrinkImage(photo));
        }}
      />
      {camera && (
        <CameraCapture
          onCancel={() => setCamera(false)}
          onPickFile={() => {
            setCamera(false);
            fileInput.current?.click();
          }}
          onCapture={complete}
        />
      )}
    </Sheet>
  );
}
