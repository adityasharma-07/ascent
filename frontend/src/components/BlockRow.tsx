import { useRef, useState } from "react";
import { api } from "../services/api";
import { CameraCapture } from "./CameraCapture";
import { CameraIcon, CheckIcon, MoreIcon } from "./icons";
import { EditBlockForm } from "./EditBlockForm";
import type { Block } from "../types/api";
import { shrinkImage } from "../utils/images";
import { rangeLabel } from "../utils/time";

// Mirrors the backend rule: these blocks are saved to the jar when finished with a photo.
const isFireflyTitle = (title: string) => title.trim().toLowerCase().startsWith("firefly");

/** One timeline row. Completing a block that needs a photo opens the camera
 *  (on phones `capture` goes straight to it; on laptops it's a file picker). */
export function BlockRow({
  block,
  isNow,
  onChange,
}: {
  block: Block;
  isNow: boolean;
  onChange: () => void;
}) {
  const fileInput = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [camera, setCamera] = useState(false);
  const [menu, setMenu] = useState(false);
  const done = block.state === "done";
  const skipped = block.state === "skipped";

  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await action();
      onChange();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  function complete() {
    if (done) return run(() => api.uncompleteBlock(block.id));
    if (block.needs_photo) return setCamera(true);
    return run(() => api.completeBlock(block.id));
  }

  function pick(action: () => Promise<unknown> | void) {
    setMenu(false);
    return action();
  }

  return (
    <li className={`block ${block.state} ${isNow ? "now" : ""}`}>
      <button
        className="check"
        onClick={complete}
        disabled={busy || skipped}
        aria-label={done ? `Mark ${block.title} not done` : `Complete ${block.title}`}
      >
        {done ? <CheckIcon /> : block.needs_photo ? <CameraIcon /> : null}
      </button>
      {camera && (
        <CameraCapture
          onCancel={() => setCamera(false)}
          onPickFile={() => {
            setCamera(false);
            fileInput.current?.click();
          }}
          onCapture={(photo) => {
            setCamera(false);
            run(() => api.completeBlock(block.id, photo));
          }}
        />
      )}
      <input
        ref={fileInput}
        type="file"
        accept="image/*"
        hidden
        onChange={(e) => {
          const photo = e.target.files?.[0];
          e.target.value = "";
          if (photo) run(async () => api.completeBlock(block.id, await shrinkImage(photo)));
        }}
      />
      {editing ? (
        <div className="block-body">
          <EditBlockForm
            block={block}
            onCancel={() => setEditing(false)}
            onSaved={() => {
              setEditing(false);
              onChange();
            }}
          />
        </div>
      ) : (
        <div className="block-body">
          <div className="block-title">{block.title}</div>
          <div className="block-meta">
            <span className="num">{rangeLabel(block.start_min, block.end_min)}</span>
            <span className="chip">{block.category}</span>
            {block.is_optional && <span className="chip soft">if time allows</span>}
            {done && block.photo_id && isFireflyTitle(block.title) && (
              <span className="chip glow">in your jar</span>
            )}
          </div>
          {block.notes && <div className="muted small notes">{block.notes}</div>}
          {block.photo_id && (
            <img
              className="proof"
              src={api.photoUrl(block.photo_id)}
              alt={`Proof for ${block.title}`}
              loading="lazy"
            />
          )}
          {error && <p className="error small">{error}</p>}
          {menu && (
            <div className="block-menu">
              <button onClick={() => pick(() => run(() => api.skipBlock(block.id)))}>
                {skipped ? "Un-skip" : "Skip"}
              </button>
              {!block.needs_photo && !skipped && (
                <button onClick={() => pick(() => fileInput.current?.click())}>
                  Finish with a photo
                </button>
              )}
              {block.needs_photo && !skipped && (
                <button
                  onClick={() =>
                    pick(() => run(() => api.updateBlock(block.id, { needs_photo: false })))
                  }
                  title="Remembered for this task on future days"
                >
                  No photo for this task
                </button>
              )}
              <button onClick={() => pick(() => setEditing(true))}>Edit</button>
              <button
                className="danger"
                onClick={() => pick(() => run(() => api.deleteBlock(block.id)))}
              >
                Delete
              </button>
            </div>
          )}
        </div>
      )}
      {!done && !editing && (
        <button
          className="icon-button"
          onClick={() => setMenu(!menu)}
          aria-label={`More for ${block.title}`}
          aria-expanded={menu}
        >
          <MoreIcon />
        </button>
      )}
    </li>
  );
}
