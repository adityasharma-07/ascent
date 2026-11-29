import { describe, expect, it } from "vitest";
import { scaledSize } from "./images";

describe("scaledSize", () => {
  it("fits the long side to the limit and keeps the aspect ratio", () => {
    expect(scaledSize(3024, 4032)).toEqual({ width: 1200, height: 1600 });
    expect(scaledSize(4032, 3024)).toEqual({ width: 1600, height: 1200 });
  });

  it("never scales small images up", () => {
    expect(scaledSize(800, 600)).toEqual({ width: 800, height: 600 });
  });
});
