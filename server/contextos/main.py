from __future__ import annotations

import os
import uvicorn

from contextos.mcp.server import app


def run() -> None:
    host = os.getenv("CONTEXTOS_HOST", "0.0.0.0")
    port = int(os.getenv("CONTEXTOS_PORT", "8765"))
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run()
