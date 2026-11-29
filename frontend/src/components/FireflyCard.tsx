import { useState } from "react";
import { api } from "../services/api";
import type { Firefly } from "../types/api";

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
  const photoCount = firefly.photo_ids.length;

  return (
    <article className="firefly">
      <img
        src={api.photoUrl(firefly.photo_ids[index])}
        alt={firefly.title}
        onClick={() => setIndex((index + 1) % photoCount)}
        title={photoCount > 1 ? "Next photo" : undefined}
      />
      <h3>{firefly.title}</h3>
      <div className="muted small num">
        {firefly.day}
        {photoCount > 1 && ` · photo ${index + 1}/${photoCount}`}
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
        {onDelete && (
          <button
            className="link small danger"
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
    </article>
  );
}
