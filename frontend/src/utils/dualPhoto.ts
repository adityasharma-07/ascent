// Combining the back and front shots into one picture, BeReal-style.

const MAX_SIDE = 1600;
export const INSET_WIDTH = 0.3;
export const INSET_MARGIN = 0.04;

/** Where the selfie goes: top-left corner, 30% of the photo's width. */
export function insetRect(width: number, insetAspect: number) {
  const w = width * INSET_WIDTH;
  const margin = width * INSET_MARGIN;
  return { x: margin, y: margin, width: w, height: w / insetAspect };
}

/** The current video frame as a canvas, at most 1600px on the long side.
 *  The front camera is mirrored so the photo matches what the preview showed. */
export function grabFrame(video: HTMLVideoElement, mirror: boolean): HTMLCanvasElement {
  const scale = Math.min(1, MAX_SIDE / Math.max(video.videoWidth, video.videoHeight));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(video.videoWidth * scale);
  canvas.height = Math.round(video.videoHeight * scale);
  const ctx = canvas.getContext("2d")!;
  if (mirror) {
    ctx.translate(canvas.width, 0);
    ctx.scale(-1, 1);
  }
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
  return canvas;
}

export function combine(back: HTMLCanvasElement, front: HTMLCanvasElement): HTMLCanvasElement {
  const canvas = document.createElement("canvas");
  canvas.width = back.width;
  canvas.height = back.height;
  const ctx = canvas.getContext("2d")!;
  ctx.drawImage(back, 0, 0);
  const r = insetRect(back.width, front.width / front.height);
  const radius = r.width * 0.12;
  ctx.save();
  ctx.beginPath();
  ctx.roundRect(r.x, r.y, r.width, r.height, radius);
  ctx.clip();
  ctx.drawImage(front, r.x, r.y, r.width, r.height);
  ctx.restore();
  ctx.lineWidth = Math.max(3, back.width * 0.006);
  ctx.strokeStyle = "#000";
  ctx.beginPath();
  ctx.roundRect(r.x, r.y, r.width, r.height, radius);
  ctx.stroke();
  return canvas;
}

export function toJpeg(canvas: HTMLCanvasElement): Promise<Blob> {
  return new Promise((resolve, reject) =>
    canvas.toBlob(
      (blob) => (blob ? resolve(blob) : reject(new Error("Couldn't save the photo"))),
      "image/jpeg",
      0.85,
    ),
  );
}
