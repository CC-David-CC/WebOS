"""Build the supplemental US town list from a local GeoNames cities1000 archive."""

import csv
import gzip
import io
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parent / "webos_weather"

# Some retired IDs hold a duplicate notice rather than a display name.
# Never index a supplied link or follow it to choose a replacement.
_METADATA = re.compile(r"\b(?:duplicate\s+of\b|https?://|www\.)", re.IGNORECASE)


def extract(archive, output):
    with gzip.open(ROOT / "cities.tsv.gz", "rt", encoding="utf8") as base:
        known = {line.split("\t", 1)[0] for line in base}
    rows = []
    with zipfile.ZipFile(archive) as source, source.open("cities1000.txt") as raw:
        table = csv.reader(
            io.TextIOWrapper(raw, encoding="utf8"),
            delimiter="\t",
            quoting=csv.QUOTE_NONE,
        )
        for record in table:
            if len(record) != 19:
                raise ValueError("Unexpected GeoNames column count")
            ident = record[0]
            if record[8] != "US" or ident in known:
                continue
            if any(_METADATA.search(name) for name in record[1:3]):
                continue
            fields = tuple(record[i] for i in (0, 1, 2, 8, 10, 4, 5, 17))
            rows.append((-int(record[14] or "0"), int(ident), "\t".join(fields) + "\n"))
            known.add(ident)
    if not rows:
        raise ValueError("Missing US town records")
    payload = "".join(line for _, _, line in sorted(rows)).encode("utf8")
    with output.open("wb") as raw, gzip.GzipFile(
        filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9
    ) as dest:
        dest.write(payload)
    print(f"{len(rows)} supplemental places")


if __name__ == "__main__":
    extract(sys.argv[1], ROOT / "us-towns.tsv.gz")
