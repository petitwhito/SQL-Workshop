"""Regression tests for following_you/req02.sql.

The query lists backup.street_logs rows whose id is absent from
public.street_logs. It used ``id NOT IN (SELECT id FROM ...)``: a single
NULL id in public.street_logs makes every NOT IN comparison UNKNOWN, so
the query silently returns no rows at all. The subquery now filters out
NULL ids.

The workshop targets PostgreSQL (see hello_roger_roger/sqlfluff), which
is not required here: the query is plain standard SQL, so the tests run
it verbatim against SQLite (stdlib only), using ATTACH to provide the
``public`` and ``backup`` schemas.
"""

import sqlite3
import unittest
from pathlib import Path

QUERY = (
    Path(__file__).resolve().parents[1] / "following_you" / "req02.sql"
).read_text(encoding="utf-8")


def run_query(public_ids, backup_ids):
    """Run req02.sql with the given ids in each street_logs table."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("ATTACH ':memory:' AS public")
        conn.execute("ATTACH ':memory:' AS backup")
        for schema in ("public", "backup"):
            conn.execute(
                f"CREATE TABLE {schema}.street_logs "
                "(id INTEGER, street_id INTEGER, created_at TEXT, "
                "person_id INTEGER)"
            )
        conn.executemany(
            "INSERT INTO public.street_logs VALUES (?, 1, 't', 1)",
            [(i,) for i in public_ids],
        )
        conn.executemany(
            "INSERT INTO backup.street_logs VALUES (?, 1, 't', 1)",
            [(i,) for i in backup_ids],
        )
        return sorted(row[0] for row in conn.execute(QUERY))
    finally:
        conn.close()


class FollowingYouReq02Test(unittest.TestCase):
    def test_rows_absent_from_public_are_returned(self):
        self.assertEqual(run_query([1, 2], [1, 2, 3, 4]), [3, 4])

    def test_null_id_in_public_does_not_empty_the_result(self):
        # Regression: with the original query this returned [].
        self.assertEqual(run_query([1, None], [1, 2, 3]), [2, 3])

    def test_null_id_in_backup_is_not_returned(self):
        self.assertEqual(run_query([1], [None, 2]), [2])

    def test_empty_public_returns_every_backup_row(self):
        self.assertEqual(run_query([], [1, 2]), [1, 2])


if __name__ == "__main__":
    unittest.main()
