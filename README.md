# ContextOS

> The missing context layer for AI-powered development

**Status**: 🚧 Under active development

## What is ContextOS?

ContextOS automatically provides your AI coding assistants with the right context from your projects.

### Quick Start

```bash
# Install
curl -fsSL https://contextos.dev/install.sh | sh

# Initialize
cd your-project
contextos init

# Use with Claude Code or VS Code
contextos serve
```

## Features

- 🧠 Smart context retrieval
- 🔌 Universal integration (MCP protocol)
- 📚 Multi-project support
- 🔒 Privacy-first (runs locally)
- ⚡ Fast (built in Rust)

## License

MIT License - see LICENSE for details

## Architecture

- **Rust workspace** (`core/`) – CLI, chunker, embeddings, and vector retrieval components.
- **Python server** (`server/`) – FastAPI MCP server exposing the project tools and REST API.
- **Docker services** – Qdrant, Postgres, Redis (see `docker-compose.yml`).

## Development Workflow

```bash
# 1. Start infrastructure
./scripts/dev-start.sh

# 2. Build CLI (from repo root)
cargo build --release -p hub-cli
export PATH="$PWD/core/target/release:$PATH"

# 3. Initialise inside your project
contextos init
contextos ingest
contextos query "what handles auth?"

# 4. Serve MCP tools
contextos serve
```

See [docs/getting-started.md](docs/getting-started.md) for a step-by-step walkthrough and [docs/api-reference.md](docs/api-reference.md) for endpoints and tool contracts.
