"""Exercise the selected Ledger module with a synthetic request and no database."""
import argparse
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
import sys
from types import SimpleNamespace
from uuid import uuid4


class Reviewed(Exception):
    """Stop at the offer check, before the gateway could publish anything."""


class OfferCheck:
    def execute(self, query, *args):
        if query != "SELECT webos_credit.public_offer()" or args:
            raise RuntimeError("Unexpected database operation during the offline check")
        raise Reviewed


def verify(module):
    ledger = object.__new__(module.PostgresLedgerGateway)
    ledger.intro_offers = True
    ledger.connect = lambda: nullcontext(OfferCheck())
    principal = SimpleNamespace(kind="registered", sid=str(uuid4()), sub="synthetic")
    request = dict(resource="ledger", operation="publish-intro-offer",
                   previous=str(uuid4()), reference=str(uuid4()), periods=1, recoveryDays=1)
    for grant in ("100000", "10000000", "10000001", 10000000, None):
        try:
            ledger.dispatch(principal, dict(request, expectedWelcome=grant))
        except Reviewed:
            if grant not in ("100000", "10000000"):
                raise RuntimeError("Incorrectly accepted a malformed or unknown signup amount")
        except module.LedgerError as error:
            if grant in ("100000", "10000000") or str(error) != "Invalid introductory terms.":
                raise RuntimeError("Selected Ledger module cannot review this grant") from error
        else:
            raise RuntimeError("The gateway skipped the offer check")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, action="append", required=True,
                        help="Trusted import directory in service search order. Repeat for each directory.")
    parser.add_argument("--sha256", required=True, help="Expected digest of webos_ledger/postgres.py")
    options = parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        parser.error("Run with python -IB to isolate the check and disable bytecode writes.")
    if any(not path.is_absolute() or not path.is_dir() for path in options.root):
        parser.error("Use absolute paths to the service import directories.")
    sys.path[:0] = [str(path) for path in options.root]
    from webos_ledger import postgres
    path = Path(postgres.__file__).resolve(strict=True)
    print("Selected Ledger module", path, flush=True)
    if path.name != "postgres.py" or sha256(path.read_bytes()).hexdigest() != options.sha256:
        raise SystemExit("The selected Ledger module differs from the pinned source.")
    verify(postgres)
    print("PASS Ledger checks both signup offers and rejects unexpected grants offline")


if __name__ == "__main__":
    main()
