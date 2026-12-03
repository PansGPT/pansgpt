"""Start the local API or worker using the API directory's .env."""

import os
import sys
from pathlib import Path


def main() -> None:
    api_dir = Path(__file__).resolve().parents[1] / "apps" / "api"
    os.chdir(api_dir)
    sys.path.insert(0, str(api_dir))
    if sys.argv[1] == "api":
        import uvicorn

        uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
    elif sys.argv[1] == "worker":
        from workers.runner import main as run_worker

        run_worker()
    else:
        raise SystemExit("Expected api or worker")


if __name__ == "__main__":
    main()
