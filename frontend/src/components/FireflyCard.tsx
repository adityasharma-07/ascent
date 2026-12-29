import { useState } from "react";
import { api } from "../services/api";
import type { Firefly } from "../types/api";
import { FireflyReplay } from "./FireflyReplay";

export function FireflyCard({
  firefly,
  onChange,
  onDelete,
}: {
  firefly: Firefly;
  onChange: (firefly: Firefly) => void;
  onDelete?: (id: string) => void;
}) {
  const [index, setIndex] = useState(0);
  const [replay, setReplay] = useState(false);
  const [menu, setMenu] = useState(false);
  const count = firefly.media.length;
  const current = firefly.media[index];
  const next = () => setIndex((index + 1) % count);

  return (
    <article className={`firefly ${firefly.is_archived ? "archived" : ""}`}>
      {current.content_type.startsWith("video/") ? (
        <video
          key={current.id}
          src={api.photoUrl(current.id)}
          controls
          playsInline
          preload="metadata"
        />
      ) : (
        <img
          src={api.photoUrl(current.id)}
          alt={firefly.title}
          onClick={next}
          title={count > 1 ? "Next" : undefined}
        />
      )}
      <h3>{firefly.title}</h3>
      <div className="muted small num">
        {firefly.day}
        {count > 1 && (
          <>
            {` · ${index + 1}/${count} `}
            <button className="link small" onClick={next}>
              next
            </button>
          </>
        )}
      </div>
      {firefly.caption && <p className="caption">{firefly.caption}</p>}
      <div className="row-actions">
        <button
          className="link small"
          onClick={async () =>
            onChange(await api.updateFirefly(firefly.id, { is_favorite: !firefly.is_favorite }))
          }
        >
          {firefly.is_favorite ? "Unfavorite" : "Favorite"}
        </button>
        {(count > 1 || current.content_type.startsWith("video/")) && (
          <button className="link small" onClick={() => setReplay(true)}>
            Replay
          </button>
        )}
        <button className="link small" onClick={() => setMenu(!menu)} aria-expanded={menu}>
          More
        </button>
      </div>
      {menu && (
        <div className="block-menu">
          <a className="menu-link" href={api.photoUrl(current.id)} download>
            Save this {current.content_type.startsWith("video/") ? "clip" : "photo"}
          </a>
          <button
            onClick={async () => {
              setMenu(false);
              onChange(await api.updateFirefly(firefly.id, { is_archived: !firefly.is_archived }));
            }}
          >
            {firefly.is_archived ? "Put back" : "Archive"}
          </button>
          {onDelete && (
            <button
              className="danger"
              onClick={async () => {
                if (!confirm("Delete this firefly and its photos?")) return;
                await api.deleteFirefly(firefly.id);
                onDelete(firefly.id);
              }}
            >
              Delete
            </button>
          )}
        </div>
      )}
      {replay && <FireflyReplay firefly={firefly} onClose={() => setReplay(false)} />}
    </article>
  );
}
