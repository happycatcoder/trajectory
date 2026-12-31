"""Generate local SQL for the Supabase editor from a private program CSV."""

import argparse
import csv
from datetime import date
from pathlib import Path

EXPORTS = Path(__file__).resolve().parents[1] / "exports"
KEY = ("program_code", "guide_year", "route")
DETAILS = (
    "name",
    "provider",
    "domains",
    "duration",
    "requirements",
    "opens",
    "deadline",
    "website",
)
COLUMNS = KEY + DETAILS


def literal(text):
    if "\x00" in text:
        raise ValueError("NUL character in input")
    return "'" + text.replace("'", "''") + "'"


def build_sql(source, year, review_until=None):
    reader = csv.DictReader(source)
    if tuple(reader.fieldnames or ()) != COLUMNS + ("published",):
        raise ValueError("Unexpected guide_programs CSV header")
    keys = set()
    values = []
    for row in reader:
        if None in row or None in row.values() or row["published"].lower() != "false":
            raise ValueError(f"Expected a complete draft at CSV line {reader.line_num}")
        key = tuple(row[col] for col in KEY)
        if row["guide_year"] != str(year) or key in keys:
            raise ValueError(
                f"Wrong year or duplicate key at CSV line {reader.line_num}"
            )
        keys.add(key)
        fields = []
        for col in COLUMNS:
            value = row[col]
            if col in ("opens", "deadline"):
                fields.append(
                    literal(date.fromisoformat(value).isoformat()) if value else "NULL"
                )
            else:
                fields.append(literal(value))
        values.append("(" + ", ".join(fields) + ")")
    if not values:
        raise ValueError("Empty program batch")

    columns = ", ".join(COLUMNS)
    rows = ",\n".join(values)
    action = "do nothing"
    if review_until:
        matches = "\n    and ".join(
            f"p.{col} is not distinct from excluded.{col}" for col in DETAILS
        )
        columns += ", published, allow_unverified, review_until"
        select = f"""select *, true, true, date '{review_until.isoformat()}'
  from incoming
  where deadline is null or deadline >= (now() at time zone 'America/Los_Angeles')::date"""
        action = f"""do update
  set published=true, allow_unverified=true, review_until=excluded.review_until
  where not p.published and not p.allow_unverified
    and p.verified_on is null and p.review_until is null
    and {matches}"""
    else:
        select = "select * from incoming"
    return f"""begin;
set local standard_conforming_strings = on;
create temporary table incoming on commit drop as
select {", ".join(COLUMNS)} from public.guide_programs with no data;
insert into incoming values
{rows};
with changed as (
  insert into public.guide_programs as p ({columns})
  {select}
  on conflict (program_code, guide_year, route) {action}
  returning program_code
)
select count(*) as changed, {len(values)} - count(*) as skipped from changed;
commit;
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=EXPORTS / "guide_programs.csv")
    parser.add_argument("--year", type=int, default=2027)
    parser.add_argument(
        "--publish-unverified-until", type=date.fromisoformat, metavar="YYYY-MM-DD"
    )
    args = parser.parse_args()
    until = args.publish_unverified_until
    with args.input.open(encoding="utf-8-sig", newline="") as source:
        sql = build_sql(source, args.year, until)
    EXPORTS.mkdir(exist_ok=True)
    mode = "publish" if until else "draft"
    path = EXPORTS / f"programs_{args.year}_{mode}.sql"
    path.write_text(sql, encoding="utf-8")
    print(f"Generated {path.name} in data-pipeline/exports. No database changes made.")


if __name__ == "__main__":
    main()
