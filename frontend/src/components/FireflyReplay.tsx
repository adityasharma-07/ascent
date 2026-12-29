import { useEffect, useState } from "react";
import { api } from "../services/api";
import type { Firefly } from "../types/api";

const PHOTO_MS = 2500;
const VIDEO_MAX_MS = 15000;

/** A firefly's photos and clips played one after another, each fading into the next. */
export function FireflyReplay({ firefly, onClose }: { firefly: Firefly; onClose: () => void }) {
  const [index, setIndex] = useState(0);
  const count = firefly.media.length;
  const item = firefly.media[index];
  const isVideo = item.content_type.startsWith("video/");

  useEffect(() => {
    // Photos hold a few seconds; a clip plays through, but never longer than the cap.
    const timer = setTimeout(
      () => setIndex((i) => (i + 1 < count ? i + 1 : i)),
      isVideo ? VIDEO_MAX_MS : PHOTO_MS,
    );
    return () => clearTimeout(timer);
  }, [index, isVideo, count]);

  return (
    <div className="playback" role="dialog" aria-label={`Replay of ${firefly.title}`}>
      <div className="playback-bars">
        {firefly.media.map((m, i) => (
          <span key={m.id} className={i <= index ? "seen" : ""} />
        ))}
      </div>
      <button className="playback-close link" onClick={onClose}>
        Close
      </button>
      {isVideo ? (
        <video
          key={item.id}
          className="playback-media fade"
          src={api.photoUrl(item.id)}
          autoPlay
          playsInline
          onEnded={() => setIndex((i) => (i + 1 < count ? i + 1 : i))}
        />
      ) : (
        <img
          key={item.id}
          className="playback-media fade"
          src={api.photoUrl(item.id)}
          alt={firefly.title}
        />
      )}
      <div className="playback-caption">
        <div className="playback-title">{firefly.title}</div>
        <div className="muted small num">{firefly.day}</div>
        {firefly.caption && <p>{firefly.caption}</p>}
      </div>
    </div>
  );
}
