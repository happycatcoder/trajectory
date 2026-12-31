import csv
from datetime import date
from io import StringIO

import pytest
from programs import COLUMNS, build_sql


def batch(*, duplicate=False, published="false"):
    source = StringIO()
    writer = csv.writer(source)
    writer.writerow((*COLUMNS, "published"))
    for _ in range(2 if duplicate else 1):
        writer.writerow(
            [
                "EX1",
                2027,
                "General",
                "Designer's lab",
                "Example",
                '{"Art","Computing"}',
                "1 week",
                "Essay",
                "",
                "2027-02-01",
                "https://example.org",
                published,
            ]
        )
    source.seek(0)
    return source


def test_draft_default_and_quoting():
    sql = build_sql(batch(), 2027)
    assert "Designer''s lab" in sql
    assert "NULL, '2027-02-01'" in sql
    assert "do nothing" in sql and "allow_unverified" not in sql


def test_explicit_publication():
    sql = build_sql(batch(), 2027, date(2027, 12, 31))
    assert "date '2027-12-31'" in sql
    assert "p.verified_on is null" in sql
    assert "p.requirements is not distinct from excluded.requirements" in sql


def test_reject_invalid_batch():
    with pytest.raises(ValueError):
        build_sql(batch(duplicate=True), 2027)
    with pytest.raises(ValueError):
        build_sql(batch(), 2028)
    with pytest.raises(ValueError):
        build_sql(batch(published="true"), 2027)
