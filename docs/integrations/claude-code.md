# Claude Code Integration

The ContextOS MCP server exposes the project-aware context tools that Claude Code can consume. This guide shows how to connect the server, verify the tools, and enable automatic context delivery inside Anthropic's IDE extension.

## Prerequisites

- ContextOS CLI (`contextos`) installed and initialised inside your project.
- Docker running locally (for Qdrant/Postgres/Redis infrastructure).
- Anthropic Claude Code extension installed (VS Code / Cursor / JetBrains).
- An OpenAI API key exported as `OPENAI_API_KEY` (or use mock embeddings by exporting `CONTEXTOS_USE_MOCK_EMBEDDINGS=1`).

## 1. Start the infrastructure

```bash
./scripts/dev-start.sh
```

This launches Qdrant on `http://localhost:6333` and the supporting services required by the MCP server.

## 2. Ingest project context

Run the CLI from the root of the repository you want Claude Code to understand:

```bash
contextos ingest
```

The command chunks your source files, generates embeddings, and stores them in Qdrant.

## 3. Launch the MCP server

Start the Python server through the CLI:

```bash
contextos serve --port 8765
```

The CLI detects the `server/` directory, sets `CONTEXTOS_CONFIG_PATH`, and executes `poetry run python -m contextos.main`. The server exposes:

- MCP tool discovery: `GET http://127.0.0.1:8765/mcp/tools/list`
- Tool execution: `POST http://127.0.0.1:8765/mcp/tools/call`
- REST query API: `POST http://127.0.0.1:8765/api/query`

## 4. Configure Claude Code

Add the example configuration to your Claude settings file (VS Code: `~/.claude/config.json`):

```json
{
  "mcpServers": {
    "contextos": {
      "command": "contextos",
      "args": ["serve"],
      "env": {
        "CONTEXTOS_PORT": "8765"
      }
    }
  }
}
```

Claude Code invokes `contextos serve`, which keeps the MCP server running inside the extension host.

## 5. Validate inside Claude

1. Open the command palette → `Claude: Manage MCP Servers` → ensure `contextos` is listed and connected.
2. Ask Claude a question that requires project knowledge (e.g., "Show me the main entry point").
3. Claude requests context snippets through the `project.query` tool, using the embeddings stored in Qdrant.

If you see empty results:

- Confirm `contextos ingest` ran after the latest code changes.
- Check the MCP logs (printed by `contextos serve`).
- Ensure `CONTEXTOS_USE_MOCK_EMBEDDINGS` is disabled when using real OpenAI embeddings.

## 6. Stop services when finished

Press `Ctrl+C` in the CLI session or stop the Claude-managed server. Tear down Docker services with:

```bash
./scripts/dev-stop.sh
```

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| Claude cannot connect to MCP | Verify `contextos serve` starts without errors and port 8765 is free. |
| Server complains about API key | Export `OPENAI_API_KEY` or enable mock mode via `CONTEXTOS_USE_MOCK_EMBEDDINGS=1`. |
| Qdrant rejects vectors | Ensure `./scripts/dev-start.sh` is running; ingestion automatically creates the collection. |
| Slow responses | Re-run `contextos ingest` to refresh embeddings and ensure Docker resources are sufficient. |

With Claude connected, every request can pull the most relevant files, decisions, and docs from your local repository automatically.
