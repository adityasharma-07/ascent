import { describe, expect, it } from "vitest";
import { EMPTY_STATUS, isRedFlag, protocolSteps } from "./recover";

describe("protocolSteps", () => {
  it("starts with water and ends with one small task", () => {
    const steps = protocolSteps(EMPTY_STATUS);
    expect(steps[0].title).toMatch(/water/);
    expect(steps.at(-1)?.title).toMatch(/small, concrete/);
  });

  it("skips what is already done", () => {
    const steps = protocolSteps({
      ...EMPTY_STATUS,
      water: true,
      eaten: true,
      shower: true,
      outside: true,
    });
    expect(steps).toHaveLength(1);
  });

  it("suggests people only when mood is the driver and nobody was around", () => {
    expect(
      protocolSteps({ ...EMPTY_STATUS, moodIsDriver: true }).some((s) => /people/.test(s.title)),
    ).toBe(true);
    expect(
      protocolSteps({ ...EMPTY_STATUS, moodIsDriver: true, nearPeople: true }).some((s) =>
        /people/.test(s.title),
      ),
    ).toBe(false);
  });
});

describe("isRedFlag", () => {
  it("flags only the listed symptoms", () => {
    expect(isRedFlag({ ...EMPTY_STATUS, symptoms: ["Chest pain"] })).toBe(true);
    expect(isRedFlag({ ...EMPTY_STATUS, symptoms: ["Tired"] })).toBe(false);
  });
});
