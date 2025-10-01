# Contributing to ContextOS

Thanks for your interest in improving ContextOS! To keep contributions smooth, please follow these guidelines:

## Getting Started

1. Fork the repository and create a topic branch.
2. Install the toolchain:
   - Rust 1.90+
   - Python 3.11 + Poetry 1.8
   - Docker with Compose
3. Run `./scripts/dev-start.sh` before working on features that touch the vector database.

## Development Workflow

```bash
# Rust - format and lint
cd core
cargo fmt
cargo clippy --all-targets --all-features

# Python - install dependencies
cd ../server
poetry install
poetry run ruff check contextos/
poetry run black contextos/
```

Ensure `cargo test --all` and `poetry run pytest` pass before opening a PR.

## Commit Messages

- Keep commits focused and descriptive.
- Reference issues when applicable (`fixes #123`).
- For release-related commits, follow the conventional format (e.g., `feat:`, `docs:`, `chore:`).

## Pull Requests

- Update documentation when behaviour changes.
- Include tests for new features or bug fixes.
- Describe validation steps in the PR body.

## Release Checklist

Before tagging a release:

- Run `cargo test --all` and `cargo clippy`.
- Run `poetry run pytest` and `poetry run ruff`.
- Execute the end-to-end workflow described in `docs/getting-started.md`.
- Ensure `./scripts/dev-stop.sh` is run to clean up Docker resources.

We appreciate your contributions!
