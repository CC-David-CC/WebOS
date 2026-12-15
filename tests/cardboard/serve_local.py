"""Review the assembled Cardboard app on 127.0.0.1 with a new, disposable database."""

import argparse
import os
import signal
import tempfile
import time
from pathlib import Path

from stack import Stack


def review():
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--viewer", type=Path, required=True)
    parser.add_argument("--backend", type=Path, required=True)
    parser.add_argument(
        "--python", type=Path, required=True, help="Python with only the packaged backend dependencies"
    )
    parser.add_argument("--port", default=18475, type=int)
    args = parser.parse_args()
    os.umask(0o077)
    if not 1024 <= args.port <= 65535:
        parser.error("Choose an unprivileged local port.")
    if not (args.backend / "webos_cardboard_backend/cardboard-ai").is_file():
        parser.error("Select a complete packaged backend with Cardboard.")
    if b"cardboard-studio" not in (args.viewer / "assets/desktop/apps.json").read_bytes():
        parser.error("Select the assembled viewer with Cardboard.")
    stop = False

    def request_stop(*_):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)
    with tempfile.TemporaryDirectory(prefix="studio-") as tmp:
        stack = Stack(args.backend, args.viewer, Path(tmp) / "review", args.port, args.python.absolute())
        with stack.running():
            print(
                f"Open {stack.origin}/ and register a test account. Choose Apps → CAD → Cardboard Studio.",
                flush=True,
            )
            print(
                "Use synthetic work only. Ctrl+C stops the server and deletes this local database.", flush=True
            )
            while not stop:
                if stack.process.poll() is not None:
                    raise RuntimeError("Local gateway exited unexpectedly.")
                time.sleep(0.5)


if __name__ == "__main__":
    review()
