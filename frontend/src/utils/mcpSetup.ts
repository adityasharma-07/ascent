// Setup snippets for connecting an AI client to Ascent's MCP endpoint.

export type McpClient = "claude-code" | "cursor" | "claude-desktop";

export function mcpSetup(client: McpClient, url: string, token: string): string {
  const header = `Authorization: Bearer ${token}`;
  switch (client) {
    case "claude-code":
      // User scope so it's available in every project, not just the current folder.
      return `claude mcp add --scope user --transport http ascent ${url} --header "${header}"`;
    case "cursor":
      return JSON.stringify(
        { mcpServers: { ascent: { url, headers: { Authorization: `Bearer ${token}` } } } },
        null,
        2,
      );
    case "claude-desktop":
      // Claude Desktop runs local servers, so mcp-remote bridges to the HTTP endpoint.
      return JSON.stringify(
        {
          mcpServers: {
            ascent: { command: "npx", args: ["-y", "mcp-remote", url, "--header", header] },
          },
        },
        null,
        2,
      );
  }
}
