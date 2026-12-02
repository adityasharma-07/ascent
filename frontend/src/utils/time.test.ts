import { describe, expect, it } from "vitest";
import {
  blockMinutes,
  clockLabel,
  minutesIntoPlanDay,
  parseClock,
  planDay,
  rangeLabel,
  shiftDay,
  toClockInput,
} from "./time";
import { nowAndNext } from "./nowNext";
import type { Block } from "../types/api";

describe("time helpers", () => {
  it("formats clock labels, including after midnight", () => {
    expect(clockLabel(975)).toBe("4:15pm");
    expect(clockLabel(720)).toBe("12pm");
    expect(clockLabel(1445)).toBe("12:05am");
    expect(rangeLabel(1385, 1445)).toBe("11:05pm–12:05am");
  });

  it("treats the small hours as the previous plan day", () => {
    expect(planDay(new Date(2026, 10, 27, 1, 30))).toBe("2026-11-26");
    expect(planDay(new Date(2026, 10, 27, 9, 0))).toBe("2026-11-27");
    expect(minutesIntoPlanDay(new Date(2026, 10, 27, 1, 30))).toBe(1530);
  });

  it("shifts days across month ends", () => {
    expect(shiftDay("2026-11-30", 1)).toBe("2026-12-01");
    expect(shiftDay("2026-12-01", -1)).toBe("2026-11-30");
  });

  it("parses HH:MM", () => {
    expect(parseClock("09:30")).toBe(570);
    expect(parseClock("25:00")).toBeNull();
  });
});

describe("editing block times", () => {
  it("round-trips through time inputs", () => {
    expect(toClockInput(975)).toBe("16:15");
    expect(toClockInput(1445)).toBe("00:05");
  });

  it("keeps late-night blocks on the right day", () => {
    expect(blockMinutes("09:00", "10:30")).toEqual({ start_min: 540, end_min: 630 });
    expect(blockMinutes("23:30", "00:30")).toEqual({ start_min: 1410, end_min: 1470 });
    expect(blockMinutes("00:30", "01:00")).toEqual({ start_min: 1470, end_min: 1500 });
    expect(blockMinutes("9am", "10:00")).toBeNull();
  });
});

describe("nowAndNext", () => {
  const block = (id: string, start: number, end: number, state: Block["state"] = "planned") =>
    ({ id, start_min: start, end_min: end, state }) as Block;

  it("finds the current and next unfinished blocks", () => {
    const blocks = [block("a", 600, 660), block("b", 660, 720), block("c", 720, 780, "done")];
    expect(nowAndNext(blocks, 630)).toMatchObject({ now: { id: "a" }, next: { id: "b" } });
    expect(nowAndNext(blocks, 700)).toMatchObject({ now: { id: "b" } });
    expect(nowAndNext(blocks, 700).next).toBeUndefined();
  });
});
