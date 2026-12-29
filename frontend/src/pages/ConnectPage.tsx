import { useEffect, useState, type FormEvent } from "react";
import { api } from "../services/api";
import type { ApiToken, NewApiToken } from "../types/api";
import { mcpSetup, type McpClient } from "../utils/mcpSetup";

const CLIENTS: { id: McpClient; label: string; where: string }[] = [
  {
    id: "claude-code",
    label: "Claude Code",
    where:
      "Run this in a terminal. Without the claude command installed (e.g. the desktop app), start it with npx -y @anthropic-ai/claude-code instead of claude. Then open a new session.",
  },
  { id: "cursor", label: "Cursor", where: "Add this to ~/.cursor/mcp.json:" },
  {
    id: "claude-desktop",
    label: "Claude Desktop",
    where: "Add this to claude_desktop_config.json (Settings, Developer, Edit Config):",
  },
];

export function ConnectPage() {
  const [tokens, setTokens] = useState<ApiToken[]>([]);
  const [name, setName] = useState("");
  const [created, setCreated] = useState<NewApiToken | null>(null);
  const [client, setClient] = useState<McpClient>("claude-code");
  const [error, setError] = useState<string | null>(null);
  const url = `${window.location.origin}/mcp`;

  useEffect(() => {
    api.tokens().then(setTokens, (e: Error) => setError(e.message));
  }, []);

  async function create(event: FormEvent) {
    event.preventDefault();
    try {
      const token = await api.createToken(name);
      setCreated(token);
      setTokens((list) => [...list, token]);
      setName("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Couldn't create a token");
    }
  }

  async function revoke(id: string) {
    await api.revokeToken(id);
    setTokens((list) => list.filter((t) => t.id !== id));
    if (created?.id === id) setCreated(null);
  }

  const setup = CLIENTS.find((c) => c.id === client)!;

  return (
    <>
      <h2 className="page-title">Connect an assistant</h2>
      <p className="muted intro">
        Connect Ascent to an AI assistant that supports MCP. It can then read your plan, build or
        rearrange your day, log water and pull memories from your jar. Finishing a block still takes
        a photo in the app.
      </p>

      <form className="card add-block" onSubmit={create}>
        <input
          placeholder="Name this connection, e.g. Claude Code"
          value={name}
          onChange={(e) => setName(e.target.value)}
          maxLength={60}
          required
        />
        <button className="primary">Create token</button>
      </form>

      {created && (
        <section className="card stack">
          <div>
            <div className="eyebrow">Your token</div>
            <code className="secret">{created.token}</code>
            <p className="muted small">
              Copy it now. Ascent only stores a hash, so it can't be shown again.
            </p>
          </div>
          <div className="tabs small-tabs">
            {CLIENTS.map((c) => (
              <button
                key={c.id}
                className={`link ${c.id === client ? "active" : ""}`}
                onClick={() => setClient(c.id)}
              >
                {c.label}
              </button>
            ))}
          </div>
          <p className="small">{setup.where}</p>
          <pre className="snippet">{mcpSetup(client, url, created.token)}</pre>
          <button
            onClick={() => navigator.clipboard.writeText(mcpSetup(client, url, created.token))}
          >
            Copy
          </button>
        </section>
      )}

      {error && <p className="error">{error}</p>}

      <h3 className="section-title">Connections</h3>
      {tokens.length === 0 ? (
        <p className="muted">No connections yet.</p>
      ) : (
        <ul className="token-list">
          {tokens.map((token) => (
            <li key={token.id}>
              <div>
                <strong>{token.name}</strong>{" "}
                <span className="muted small num">{token.prefix}…</span>
                <div className="muted small">
                  {token.last_used_at
                    ? `Last used ${new Date(token.last_used_at).toLocaleString()}`
                    : "Not used yet"}
                </div>
              </div>
              <button className="link small danger" onClick={() => revoke(token.id)}>
                Revoke
              </button>
            </li>
          ))}
        </ul>
      )}
      <p className="muted small">
        Server URL: <span className="num">{url}</span>
      </p>
    </>
  );
}
