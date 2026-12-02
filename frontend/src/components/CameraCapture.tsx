import { useCallback, useEffect, useRef, useState } from "react";
import { combine, grabFrame, toJpeg } from "../utils/dualPhoto";

type Step = "back" | "front" | "review" | "error";
const MODE_KEY = "ascent.dualCamera";
const SELFIE_COUNTDOWN = 2;

/** Takes a photo with the back camera, and in dual mode a selfie right after,
 *  combined into one picture. Phones can't run both cameras at once, so it
 *  switches between them. Falls back to the photo picker if there's no camera. */
export function CameraCapture({
  onCapture,
  onCancel,
  onPickFile,
}: {
  onCapture: (photo: Blob) => void;
  onCancel: () => void;
  onPickFile: () => void;
}) {
  const video = useRef<HTMLVideoElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const [dual, setDual] = useState(() => localStorage.getItem(MODE_KEY) !== "single");
  const [step, setStep] = useState<Step>("back");
  const [countdown, setCountdown] = useState(0);
  const [result, setResult] = useState<{ blob: Blob; url: string } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const stop = () => {
    stream.current?.getTracks().forEach((track) => track.stop());
    stream.current = null;
  };

  const start = useCallback(async (facingMode: "environment" | "user") => {
    stop();
    if (!navigator.mediaDevices?.getUserMedia)
      throw new Error("This browser can't open the camera.");
    stream.current = await navigator.mediaDevices.getUserMedia({
      video: { facingMode },
      audio: false,
    });
    video.current!.srcObject = stream.current;
    await video.current!.play();
  }, []);

  const fail = (e: unknown) => {
    stop();
    const denied = e instanceof DOMException && e.name === "NotAllowedError";
    setError(
      denied
        ? "Camera access is blocked for Ascent."
        : e instanceof Error
          ? e.message
          : "The camera didn't open.",
    );
    setStep("error");
  };

  useEffect(() => {
    start("environment").catch(fail);
    return stop;
  }, [start]);

  useEffect(() => {
    return () => {
      if (result) URL.revokeObjectURL(result.url);
    };
  }, [result]);

  async function finish(canvas: HTMLCanvasElement) {
    stop();
    const blob = await toJpeg(canvas);
    setResult({ blob, url: URL.createObjectURL(blob) });
    setStep("review");
  }

  async function shutter() {
    try {
      const back = grabFrame(video.current!, false);
      if (!dual) return finish(back);
      setStep("front");
      await start("user");
      for (let n = SELFIE_COUNTDOWN; n > 0; n--) {
        setCountdown(n);
        await new Promise((r) => setTimeout(r, 1000));
      }
      setCountdown(0);
      await finish(combine(back, grabFrame(video.current!, true)));
    } catch (e) {
      fail(e);
    }
  }

  function retake() {
    setResult(null);
    setStep("back");
    start("environment").catch(fail);
  }

  function toggleMode() {
    localStorage.setItem(MODE_KEY, dual ? "single" : "dual");
    setDual(!dual);
  }

  return (
    <div className="camera" role="dialog" aria-label="Camera">
      <div className="camera-top">
        <button className="link" onClick={onCancel}>
          Cancel
        </button>
        {step === "back" && (
          <button className="link" onClick={toggleMode}>
            {dual ? "Dual: on" : "Dual: off"}
          </button>
        )}
      </div>

      {step === "error" ? (
        <div className="page narrow stack">
          <p>{error}</p>
          <button className="primary" onClick={onPickFile}>
            Choose a photo instead
          </button>
        </div>
      ) : step === "review" && result ? (
        <>
          <img className="camera-view" src={result.url} alt="Your photo" />
          <div className="camera-bottom">
            <button onClick={retake}>Retake</button>
            <button className="primary" onClick={() => onCapture(result.blob)}>
              Use photo
            </button>
          </div>
        </>
      ) : (
        <>
          <video
            ref={video}
            className={`camera-view ${step === "front" ? "mirrored" : ""}`}
            playsInline
            muted
          />
          {step === "front" && (
            <div className="camera-hint">
              {countdown > 0 ? `Now you · ${countdown}` : "Now you"}
            </div>
          )}
          <div className="camera-bottom">
            <button className="link" onClick={onPickFile}>
              Library
            </button>
            <button
              className="shutter"
              onClick={shutter}
              disabled={step !== "back"}
              aria-label="Take photo"
            />
            <span className="muted small">{dual ? "then a selfie" : ""}</span>
          </div>
        </>
      )}
    </div>
  );
}
