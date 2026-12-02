import { describe, expect, it } from "vitest";
import { insetRect } from "./dualPhoto";

describe("insetRect", () => {
  it("puts the selfie in the top-left at 30% width, keeping its shape", () => {
    expect(insetRect(1200, 3 / 4)).toEqual({ x: 48, y: 48, width: 360, height: 480 });
  });
});
