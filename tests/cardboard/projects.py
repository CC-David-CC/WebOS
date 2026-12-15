"""Independent student fixtures and a three-way comparison of revisions, bytes and cells."""

import json
from base64 import b64decode, b64encode
from hashlib import sha256
from uuid import uuid4

PAVILION = "Lightwell Pavilion"
TERRAIN = "Terraced Hill"


def canonical(document):
    return json.dumps(document, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def digest(document):
    return sha256(canonical(document)).hexdigest()


def rectangle(x, y, right, bottom):
    return {(i, j) for i in range(x, right + 1) for j in range(y, bottom + 1)}


def model(name, layers, thickness=3000, width=16, depth=20, side=12700):
    return dict(
        name=name,
        tile_size_um=side,
        thickness_um=thickness,
        width_cells=width,
        depth_cells=depth,
        layers={
            str(z): [list(p) for p in sorted(level, key=lambda pt: pt[::-1])]
            for z, level in sorted(layers.items())
            if level
        },
    )


def pavilion(stage=0):
    envelope = rectangle(2, 4, 12, 15) - rectangle(3, 5, 11, 14)
    levels = {}
    for z in range(18):
        level = envelope | rectangle(7, 4, 7, 9)
        if z < 13:
            level -= {(5, 15), (6, 15)}
        if 6 <= z < 12:
            level -= rectangle(12, 7, 12, 11) | rectangle(8, 15, 10, 15)
        levels[z] = level
    levels[18] = levels[19] = rectangle(1, 3, 13, 16) - rectangle(5, 8, 8, 10)
    levels[20] = levels[21] = rectangle(4, 7, 9, 11) - rectangle(5, 8, 8, 10)
    if stage >= 1:
        levels[22] = rectangle(4, 7, 9, 11)
    if stage >= 2:
        levels[23] = rectangle(5, 8, 8, 10)
    return model(PAVILION, levels)


def terrain():
    levels = {z: rectangle(1 + z, 2 + z, 14 - z, 17 - z) for z in range(6)}
    levels[6] = rectangle(6, 7, 9, 12)
    levels[7] = rectangle(7, 8, 8, 11)
    return model(TERRAIN, levels, thickness=4500)


def identity(row):
    return dict(project=row["id"], expectedRevision=row["acceptedRevision"])


def save_fields(document, row=None, project=None):
    fields = identity(row) if row else dict(project=project or str(uuid4()), expectedRevision=None)
    return dict(**fields, title=document["name"], data=b64encode(canonical(document)).decode("ascii"))


def lookup(student, name, archived=False):
    listing = student.request("archived-list" if archived else "project-list", {"after": None})
    (result,) = [p for p in listing["projects"] if p["title"] == name]
    return result


def verify_project(student, expected, *, approved=False, row=None):
    """Read the signed response and query normalized PostgreSQL facts independently."""
    latest = lookup(student, expected["name"])
    row = row or latest
    item = identity(row)
    history = student.request("project-history", {**item, "expectedRevision": None})["editions"]
    (version,) = [h for h in history if h["acceptedRevision"] == row["acceptedRevision"]]
    ordinal, owner = version["ordinal"], student.who
    assert version["title"] == expected["name"]
    assert version["approvedDigest"] == (digest(expected) if approved else None)
    if latest == row:
        opened = student.request("project-open", item)
        raw = b64decode(opened.pop("data"), validate=True)
        assert opened == row
    else:
        # project-open deliberately conflicts on an old head. The UI exports this exact
        # history token. Independently re-read the associated PostgreSQL byte stream.
        with student.stack.db() as db:
            (raw,) = db.execute(
                """SELECT webos_files.revision_bytes(subject,%s,%s)
                                 FROM webos_identity.account WHERE username=%s""",
                (row["id"], ordinal, owner),
            ).fetchone()
    assert sha256(raw).hexdigest() == row["sha256"] and len(raw) == row["bytes"]
    assert json.loads(raw) == expected
    with student.stack.db() as db:
        (result,) = db.execute(
            """
            SELECT d.subject,d.name,d.width_cells,d.depth_cells,d.tile_size_um,d.thickness_um,
                   r.actor,r.digest,r.codec,r.opaque_digest,r.export_size,p.canonical_sha256
              FROM webos_cardboard.design d JOIN webos_identity.account a USING(subject)
              JOIN webos_files.revision r ON (d.subject,d.item,d.ordinal)=(r.subject,r.id,r.ordinal)
              LEFT JOIN webos_cardboard.approval p ON (p.subject,p.item,p.ordinal)=(d.subject,d.item,d.ordinal)
             WHERE a.username=%s AND d.item=%s AND d.ordinal=%s
        """,
            (owner, row["id"], ordinal),
        ).fetchall()
        subject = result[0]
        assert result == (
            subject,
            expected["name"],
            expected["width_cells"],
            expected["depth_cells"],
            expected["tile_size_um"],
            expected["thickness_um"],
            subject,
            row["sha256"],
            "cardboard/1",
            None,
            len(raw),
            version["approvedDigest"],
        ), result
        cells = db.execute(
            """SELECT z,y,x FROM webos_cardboard.cell
                           WHERE subject=%s AND item=%s AND ordinal=%s ORDER BY z,y,x""",
            (subject, row["id"], ordinal),
        ).fetchall()
    want = sorted((int(z), y, x) for z, group in expected["layers"].items() for x, y in group)
    assert cells == want, (len(cells), len(want), sorted(set(cells) ^ set(want))[:10])
    receipt = {
        **row,
        "ordinal": ordinal,
        "cells": len(cells),
        "geometrySHA256": digest(expected),
        "approvedDigest": version["approvedDigest"],
        "layers": len(expected["layers"]),
        "dimensions": {k: v for k, v in expected.items() if k.endswith(("_um", "_cells"))},
    }
    student.metrics.setdefault("verifiedRows", []).append(receipt)
    return row, ordinal
