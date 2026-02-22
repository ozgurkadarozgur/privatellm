"""Script entrypoint.

This project is now a FastAPI app.

Recommended:
  uvicorn privatellm.api.app:app --host 0.0.0.0 --port 8000

This file exists mainly for convenience / backward compatibility.
"""

from __future__ import annotations

import uvicorn


def main() -> int:
    uvicorn.run("privatellm.api.app:app", host="0.0.0.0", port=8000, reload=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
