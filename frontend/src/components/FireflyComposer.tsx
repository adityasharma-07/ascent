import { useState, type FormEvent } from "react";
import { api } from "../services/api";
import type { Firefly } from "../types/api";
import { shrinkImage } from "../utils/images";
import { CameraCapture } from "./CameraCapture";
import { planDay } from "../utils/time";

const MAX_PHOTOS = 10;

export function FireflyComposer({ onSaved }: { onSaved: (firefly: Firefly) => void }) {
  const [title, setTitle] = useState("");
  const [caption, setCaption] = useState("");
  const [day, setDay] = useState(planDay());
  const [photos, setPhotos] = useState<File[]>([]);
  const [busy, setBusy] = useState(false);
  const [camera, setCamera] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (photos.length === 0) return setError("Add at least one photo");
    setBusy(true);
    setError(null);
    try {
      // Photos are resized; videos go up as recorded.
      const shrunk = await Promise.all(
        photos.map((file) => (file.type.startsWith("video/") ? file : shrinkImage(file))),
      );
      onSaved(await api.createFirefly(day, title, caption, shrunk));
      setTitle("");
      setCaption("");
      setPhotos([]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't save it");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card composer" onSubmit={submit}>
      <input
        placeholder="What happened?"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        maxLength={120}
        required
      />
      <textarea
        placeholder="A line or two to remember it by (optional)"
        value={caption}
        onChange={(e) => setCaption(e.target.value)}
        rows={2}
      />
      <div className="composer-row">
        <input type="date" value={day} onChange={(e) => setDay(e.target.value)} aria-label="Day" />
        <label className="file-button">
          {photos.length
            ? `${photos.length} file${photos.length === 1 ? "" : "s"}`
            : "Add photos or videos"}
          <input
            type="file"
            accept="image/*,video/*"
            multiple
            hidden
            onChange={(e) => setPhotos(Array.from(e.target.files ?? []).slice(0, MAX_PHOTOS))}
          />
        </label>
        <button type="button" onClick={() => setCamera(true)}>
          Take a photo
        </button>
        <button className="primary" disabled={busy}>
          Save firefly
        </button>
      </div>
      {error && <p className="error small">{error}</p>}
      {camera && (
        <CameraCapture
          onCancel={() => setCamera(false)}
          onPickFile={() => setCamera(false)}
          onCapture={(photo) => {
            setCamera(false);
            const file = new File([photo], "photo.jpg", { type: "image/jpeg" });
            setPhotos((list) => [...list, file].slice(0, MAX_PHOTOS));
          }}
        />
      )}
    </form>
  );
}
