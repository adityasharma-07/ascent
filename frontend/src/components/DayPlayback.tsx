import { useEffect, useState } from "react";
import { api } from "../services/api";
import type { Playback } from "../types/api";
import { clockLabel } from "../utils/time";
import { ReflectionForm } from "./ReflectionForm";

const PHOTO_SECONDS = 4;

/** The day's photos as a full-screen story, ending on a summary and reflection. */
export function DayPlayback({ day, onClose }: { day: string; onClose: () => void }) {
  const [playback, setPlayback] = useState<Playback | null>(null);
  const [index, setIndex] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.playback(day).then(setPlayback, (e: Error) => setError(e.message));
  }, [day]);

  const slides = playback ? playback.items.length + 1 : 0;
  const item = playback?.items[index];
  const isVideo = item?.content_type.startsWith("video/");

  // Photos advance on a timer; videos advance when they end.
  useEffect(() => {
    if (!item || isVideo) return;
    const timer = setTimeout(() => setIndex((i) => i + 1), PHOTO_SECONDS * 1000);
    return () => clearTimeout(timer);
  }, [item, isVideo]);

  const go = (step: number) => setIndex((i) => Math.min(Math.max(i + step, 0), slides - 1));

  return (
    <div className="playback" role="dialog" aria-label="Day playback">
      <div className="playback-bars">
        {Array.from({ length: slides }, (_, i) => (
          <span key={i} className={i < index ? "seen" : i === index ? "current" : ""} />
        ))}
      </div>
      <button className="playback-close link" onClick={onClose} aria-label="Close playback">
        Close
      </button>

      {error && <p className="error">{error}</p>}

      {item ? (
        <>
          {isVideo ? (
            <video
              key={item.media_id}
              className="playback-media"
              src={api.photoUrl(item.media_id)}
              autoPlay
              muted
              playsInline
              onEnded={() => go(1)}
            />
          ) : (
            <img
              key={item.media_id}
              className="playback-media"
              src={api.photoUrl(item.media_id)}
              alt={item.title}
            />
          )}
          <div className="playback-caption">
            <div className="eyebrow">
              {item.kind === "firefly"
                ? "Firefly"
                : item.start_min !== null
                  ? clockLabel(item.start_min)
                  : ""}
            </div>
            <div className="playback-title">{item.title}</div>
            {item.caption && <div className="small">{item.caption}</div>}
          </div>
          <button className="playback-tap left" onClick={() => go(-1)} aria-label="Previous" />
          <button className="playback-tap right" onClick={() => go(1)} aria-label="Next" />
        </>
      ) : (
        playback && (
          <div className="playback-end page narrow">
            <h2>That was your day</h2>
            {playback.items.length === 0 && (
              <p className="muted">
                No photos yet. Finish blocks with a photo and they'll play here.
              </p>
            )}
            <p>
              Score <span className="num">{playback.summary.score}</span> ·{" "}
              <span className="num">
                {playback.summary.done}/{playback.summary.planned}
              </span>{" "}
              blocks done · water{" "}
              <span className="num">
                {playback.summary.water_quarters / 4}/{playback.summary.water_goal_quarters / 4}
              </span>
            </p>
            <h3>Reflect</h3>
            <ReflectionForm day={day} saved={playback.reflection} />
            {playback.items.length > 0 && (
              <button className="link" onClick={() => setIndex(0)}>
                Watch again
              </button>
            )}
          </div>
        )
      )}
    </div>
  );
}
