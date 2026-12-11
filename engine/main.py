"""Entry point: run the local engine API.

Usage (from the project root):
    python -m engine.main
"""
from __future__ import annotations

import uvicorn

HOST = "127.0.0.1"
PORT = 8756


def main() -> None:
    uvicorn.run("engine.api:app", host=HOST, port=PORT, reload=False)


if __name__ == "__main__":
    main()
