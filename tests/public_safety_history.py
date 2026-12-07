"""Compare historical public safety values from a restored dump with an upgraded database."""

from collections import Counter
from hashlib import sha256
import json
import os

import psycopg
from psycopg import sql


SOURCE_TABLES = {
    ("webos_helpdesk", "incident_case"),
    ("webos_helpdesk", "incident_photo"),
    ("webos_shifts", "patrol_observation"),
    ("webos_shifts", "patrol_round"),
}


def table_columns(db):
    result = {}
    for schema, name, column in db.execute(
        """SELECT c.table_schema,c.table_name,c.column_name
           FROM information_schema.columns c JOIN information_schema.tables t
             ON (c.table_schema,c.table_name)=(t.table_schema,t.table_name)
           WHERE t.table_type='BASE TABLE' AND c.table_schema IN ('police','webos_helpdesk','webos_shifts')
           ORDER BY c.table_schema,c.table_name,c.ordinal_position"""
    ):
        if schema == "police" or (schema, name) in SOURCE_TABLES:
            result.setdefault((schema, name), []).append(column)
    return result


def row_digest_counts(db, table, columns):
    """Hash exact original column projections without logging subjects or user content."""
    statement = sql.SQL("SELECT to_jsonb(row)::text FROM (SELECT {} FROM {}) row").format(
        sql.SQL(",").join(map(sql.Identifier, columns)), sql.Identifier(*table),
    )
    with db.cursor() as cursor:
        return Counter(sha256(row[0].encode("utf-8")).digest() for row in cursor.stream(statement))


def main():
    result = {}
    with psycopg.connect(os.environ["PUBLIC_SAFETY_LEGACY_DSN"]) as old, psycopg.connect(
        os.environ["POLICE_DSN"]
    ) as upgraded:
        for db in (old, upgraded):
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            db.execute("SET LOCAL TIME ZONE 'UTC'")
        original = table_columns(old)
        if not original or not any(schema == "police" for schema, _ in original):
            raise AssertionError("The restored dump has no historical police tables.")
        latest = table_columns(upgraded)
        for table, columns in original.items():
            matched = set(columns).issubset(latest.get(table, ()))
            if not matched:
                raise AssertionError(f"Original table or columns are missing from {table}.")
            expected = row_digest_counts(old, table, columns)
            observed = row_digest_counts(upgraded, table, columns)
            failures = sum((expected - observed).values())
            if failures:
                raise AssertionError(f"{table}: {failures} pre-upgrade rows are missing or changed.")
            result[".".join(table)] = {
                "preservedRows": sum(expected.values()),
                "additionalRows": sum((observed - expected).values()),
                "historicalSHA256": sha256(b"".join(sorted(expected.elements()))).hexdigest(),
            }
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
