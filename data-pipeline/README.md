# Offline program imports

Run these commands from the repository root with Python 3.13. The generator reads a local CSV and writes SQL for the Supabase SQL Editor. It does not need credentials or connect to a database. Apply both [schema migrations](../supabase/migrations/) in order on a fresh database before using these scripts.

## Input

Keep the CSV in `data-pipeline/exports/guide_programs.csv`. You can also pass a local path using `--input`. The exact header and one fictional example follow.

```csv
program_code,guide_year,route,name,provider,domains,duration,requirements,opens,deadline,website,published
EX1,2027,General,Design Lab,Example College,"{""Art"",""Computing""}",1 week,Essay,,2027-02-01,https://example.org,false
```

Use PostgreSQL text array syntax for domains. Leave unknown dates empty. Use YYYY-MM-DD for known dates. Each program code, year and route combination must be unique. All input rows must have published set to false. The year defaults to 2027 and can be changed with `--year`.

## Generate a draft batch

```sh
uv run python data-pipeline/imports/programs.py
```

Open `data-pipeline/exports/programs_2027_draft.sql` and review it before executing it in the intended project. It inserts missing drafts and leaves existing rows unchanged.

## Publish a selected unverified batch

Only include programs intended for public access. To allow public reads through December 31, 2027, run

```sh
uv run python data-pipeline/imports/programs.py --publish-unverified-until 2027-12-31
```

Review `data-pipeline/exports/programs_2027_publish.sql` before running it as owner. This script inserts missing programs and publishes identical unmanaged drafts. It skips past deadlines, edited drafts and previously managed rows. It leaves verified_on blank. Review the changed and skipped counts after execution. Public reads end after the earlier of the deadline and the cutoff, using Pacific dates.

Each run replaces the generated file for the selected year and action. Both files contain the catalog. Keep generated files, raw inputs and intermediate data in the ignored exports, imports/raw and staging directories.

## Pathways

Keep individual research records offline. Require evidence, reuse and privacy reviews before releasing aggregates. The program importer never touches Pathways or cohort tables.
