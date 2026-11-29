import type { Block } from "../types/api";

/** The block happening now and the next unfinished one after it. */
export function nowAndNext(blocks: Block[], minute: number): { now?: Block; next?: Block } {
  const open = blocks
    .filter((b) => b.state === "planned")
    .sort((a, b) => a.start_min - b.start_min);
  const now = open.find((b) => b.start_min <= minute && minute < b.end_min);
  const next = open.find((b) => b.start_min > minute && b !== now);
  return { now, next };
}
