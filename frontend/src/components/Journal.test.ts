import { describe, expect, it } from "vitest";
import { toMarkdown } from "./Journal";

describe("toMarkdown", () => {
  it("writes one section per day and skips empty fields", () => {
    const text = toMarkdown([
      {
        day: "2026-11-26",
        mood: 4,
        energy: null,
        best_part: "Lunch with friends",
        hardest: null,
        did: null,
        learned: "Start earlier",
        tomorrow: null,
      },
    ]);
    expect(text).toContain("## 2026-11-26");
    expect(text).toContain("mood 4/5");
    expect(text).toContain("**Felt good:** Lunch with friends");
    expect(text).not.toContain("Was hard");
  });
});
