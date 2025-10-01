# Getting Started

This guide walks through the minimal steps required to initialise ContextOS in a project and feed your AI coding assistant with relevant context.

## 1. Install the CLI

```bash
# from the ContextOS repository root
cargo build --release -p hub-cli
export PATH="$PWD/core/target/release:$PATH"
```

(An installation script will be published as part of the release. For now, build the binary locally.)

## 2. Start the infrastructure

ContextOS relies on Qdrant, Postgres, and Redis. Launch them with Docker Compose:

```bash
./scripts/dev-start.sh
```

Check that Qdrant is up:

```bash
curl http://localhost:6333
```

## 3. Initialise a project

Inside the repository you want to index:

```bash
contextos init --name "My Project"
```

The command creates `.contextos.yaml` and a `.contextos/` data directory.

## 4. Ingest files

Run ingestion to chunk and embed your sources:

```bash
contextos ingest
```

You can supply explicit paths or tags:

```bash
contextos ingest src docs --tags rust backend
```

## 5. Query the context

Search for relevant snippets from the command line:

```bash
contextos query "How does authentication middleware work?"
```

## 6. Launch the MCP server

```bash
contextos serve
```

By default the server listens on port `8765` and reads `.contextos.yaml`. Clients (Claude Code, Cursor, etc.) can connect via the MCP protocol.

## 7. Shut everything down

Press `Ctrl+C` to stop the server and run:

```bash
./scripts/dev-stop.sh
```

## Troubleshooting

- **Missing OpenAI key** – set `OPENAI_API_KEY` or export `CONTEXTOS_USE_MOCK_EMBEDDINGS=1` during development.
- **Vectors rejected by Qdrant** – ensure Docker is running and the infrastructure was started before `contextos ingest`.
- **No results** – re-run ingestion after large code changes and verify `.contextos.yaml` includes the paths you expect.
