"""Cloud Run entry for the test interface.

Reads the application role's password from /dbsecret, a volume shared with the log container only,
and serves on port 8001 until the task ends. The task ends when the harness container exits.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

SECRET = Path(os.environ.get("DB_SECRET_FILE", "/dbsecret/app_password"))


def main() -> int:
    deadline = time.time() + 120
    while not SECRET.exists():
        if time.time() > deadline:
            raise SystemExit("the log's password file never appeared")
        time.sleep(1)
    user, db = os.environ.get("APP_DB_USER", "app"), os.environ.get("POSTGRES_DB", "honest_alpha")
    env = dict(os.environ, DATABASE_URL=f"postgresql://{user}:{SECRET.read_text().strip()}@localhost:5432/{db}")
    # The task ends when the harness container exits. A container that stops earlier would end the
    # task for everyone, so this one serves until the platform stops it.
    return subprocess.call(["test-interface"], env=env)


if __name__ == "__main__":
    sys.exit(main())
