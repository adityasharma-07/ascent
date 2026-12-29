import { describe, expect, it } from "vitest";
import type { ProgressDay } from "../types/api";
import { shade } from "./Heatmap";

const day = (score: number, planned = 3): ProgressDay => ({
  day: "2026-11-26",
  score,
  done: 0,
  planned,
  photos: 0,
  water_quarters: 0,
});

describe("shade", () => {
  it("leaves unplanned days empty", () => expect(shade(day(90, 0))).toBe(0));
  it("steps up with the score", () => {
    expect([10, 40, 60, 80].map((s) => shade(day(s)))).toEqual([1, 2, 3, 4]);
  });
});
