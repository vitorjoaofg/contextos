# API Reference

ContextOS exposes both MCP tools and a lightweight REST API. The CLI wraps the most common operations, but external clients can integrate directly with these endpoints.

## MCP Tools

### `project.info`
- **Description:** returns project metadata and provider settings.
- **Arguments:** none.
- **Response:**
  ```json
  {
    "project": {"id": "my-project", "name": "My Project", "tags": []},
    "retrieval": {"top_k": 10, "min_score": 0.7},
    "providers": {"embeddings": {...}, "vector_store": {...}}
  }
  ```

### `project.query`
- **Description:** runs a semantic search across indexed chunks.
- **Arguments:**
  - `query` *(string, required)* – natural language query.
  - `top_k` *(integer, optional)* – override default number of results.
- **Response:**
  ```json
  {
    "results": [
      {
        "chunk": {
          "id": "...",
          "project_id": "my-project",
          "content": "fn main() { ... }",
          "metadata": {
            "file_path": "src/main.rs",
            "chunk_type": "code",
            "language": "rust",
            "tags": [],
            "created_at": 1700000000,
            "line_start": 0,
            "line_end": 50,
            "file_hash": "..."
          }
        },
        "score": 0.92
      }
    ]
  }
  ```

## REST API

### `GET /health`
Checks the server status. Returns `{"status": "ok"}` when ready.

### `GET /mcp/tools/list`
Returns the list of available tools for MCP clients.

### `POST /mcp/tools/call`
Invokes an MCP tool. Body accepts `name` and `arguments` just like the MCP protocol.

### `POST /api/query`
Convenience endpoint mirroring `project.query`.

**Request:**
```json
{
  "query": "Explain the telemetry pipeline",
  "top_k": 5
}
```

**Response:**
```json
{
  "results": [ ... SearchResult objects ... ]
}
```

## CLI Commands

### `contextos init`
Initialises `.contextos.yaml` and `.contextos/` in the current directory.

### `contextos info`
Displays project metadata, provider configuration, and retrieval parameters.

### `contextos ingest`
Scans files, chunks content, generates embeddings, and pushes them to Qdrant. Accepts optional paths and tags.

### `contextos query "question"`
Queries the vector store and prints scored snippets.

### `contextos serve`
Starts the MCP/REST server. Accepts `--port`. Respects `CONTEXTOS_SERVER_PATH` to locate the Python package.

## Error Codes

- `EmbeddingsError` – OpenAI request failed or returned no embeddings.
- `VectorStoreError` – Qdrant rejected the request or is unreachable.
- `ConfigError` – `.contextos.yaml` is missing fields or cannot be parsed.
- `ProjectNotFound` – `.contextos.yaml` not found in the current directory.

## Versioning

- CLI/Server version: `0.1.0` (workspace package version).
- API changes will follow semantic versioning; breaking changes bump the minor version during the alpha phase.
