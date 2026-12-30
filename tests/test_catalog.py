from datetime import date

from catalog import upcoming


def test_multi_domain_and_deadline_boundaries():
    today = date(2026, 12, 29)
    rows = [
        {
            "name": "Solar lab",
            "provider": "Example",
            "domains": ["Engineering", "Computing"],
            "deadline": deadline,
        }
        for deadline in (None, "2027-01-06", "2027-01-05", "2026-12-29", "2026-12-28")
    ]
    for domain in ("Engineering", "Computing", "All"):
        assert upcoming(rows, today, "solar", domain, True) == [rows[3], rows[2]]
    assert upcoming(rows, today, "", "All", False) == [
        rows[3],
        rows[2],
        rows[1],
        rows[0],
    ]
