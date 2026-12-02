import { describe, expect, it } from "vitest";
import { mcpSetup } from "./mcpSetup";

const URL = "https://ascent.example.com/mcp";

describe("mcpSetup", () => {
  it("builds the Claude Code command", () => {
    expect(mcpSetup("claude-code", URL, "asc_x")).toBe(
      'claude mcp add --scope user --transport http ascent https://ascent.example.com/mcp --header "Authorization: Bearer asc_x"',
    );
  });

  it("builds config files that parse as JSON", () => {
    const cursor = JSON.parse(mcpSetup("cursor", URL, "asc_x"));
    expect(cursor.mcpServers.ascent).toEqual({
      url: URL,
      headers: { Authorization: "Bearer asc_x" },
    });
    const desktop = JSON.parse(mcpSetup("claude-desktop", URL, "asc_x"));
    expect(desktop.mcpServers.ascent.args).toContain(URL);
  });
});
