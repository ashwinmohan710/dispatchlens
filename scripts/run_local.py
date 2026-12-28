"""Run DispatchLens without Docker using an embedded PostgreSQL."""

import os
import sys
import tempfile

import pgserver
import uvicorn

sys.path.insert(0, os.getcwd())


def main() -> None:
    database = pgserver.get_server(os.path.join(tempfile.gettempdir(), "dispatchlens-pg"))
    os.environ["DATABASE_URL"] = database.get_uri()
    uvicorn.run("dispatchlens.app:app", port=8091, log_level="warning")


if __name__ == "__main__":
    main()
