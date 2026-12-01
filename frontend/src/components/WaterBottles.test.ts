import { describe, expect, it } from "vitest";
import { bottleLevels, waterLabel } from "./WaterBottles";

describe("water bottles", () => {
  it("fills bottles in order by quarters", () => {
    expect(bottleLevels(0, 12)).toEqual([0, 0, 0]);
    expect(bottleLevels(5, 12)).toEqual([1, 0.25, 0]);
    expect(bottleLevels(14, 12)).toEqual([1, 1, 1]);
  });

  it("says how much is done", () => {
    expect(waterLabel(0, 12)).toBe("0 of 3 bottles");
    expect(waterLabel(2, 12)).toBe("½ of 3 bottles");
    expect(waterLabel(7, 12)).toBe("1¾ of 3 bottles");
    expect(waterLabel(12, 12)).toBe("All 3 bottles done");
  });
});
