import { useEffect, useState, type FormEvent } from "react";
import { api } from "../services/api";
import type { Capture } from "../types/api";
import { Sheet } from "./Sheet";

/** A place to drop a thought without losing the moment, and to deal with it later. */
export function CaptureSheet({
  onClose,
  onAddBlock,
}: {
  onClose: () => void;
  onAddBlock: (text: string) => void;
}) {
  const [items, setItems] = useState<Capture[] | null>(null);
  const [text, setText] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.captures().then(setItems, (e: Error) => setError(e.message));
  }, []);

  async function add(event: FormEvent) {
    event.preventDefault();
    if (!text.trim()) return;
    try {
      const made = await api.addCapture(text);
      setItems((list) => [made, ...(list ?? [])]);
      setText("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't save");
    }
  }

  async function remove(id: string) {
    await api.deleteCapture(id);
    setItems((list) => list?.filter((c) => c.id !== id) ?? null);
  }

  return (
    <Sheet title="Inbox" onClose={onClose}>
      <form className="stack" onSubmit={add}>
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Something to deal with later"
          maxLength={500}
          autoFocus
        />
        <button className="primary">Save</button>
      </form>
      {error && <p className="error small">{error}</p>}
      <ul className="capture-list">
        {items?.map((item) => (
          <li key={item.id}>
            <span>{item.text}</span>
            <span className="row-buttons">
              <button
                className="link small"
                onClick={async () => {
                  await remove(item.id);
                  onAddBlock(item.text);
                }}
              >
                Make a block
              </button>
              <button className="link small danger" onClick={() => remove(item.id)}>
                Delete
              </button>
            </span>
          </li>
        ))}
      </ul>
      {items?.length === 0 && <p className="muted small">Nothing in the inbox.</p>}
    </Sheet>
  );
}
