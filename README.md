# Trajectory

Streamlit renders Explore and Pathways. The Python module `catalog.py` reads from Supabase or generates local examples. Both run in the same process.

## Local demo

From the project root with uv installed, run

```sh
uv sync --locked
uv run streamlit run app.py --server.address 127.0.0.1
```

Open [Trajectory](http://127.0.0.1:8501). The default demo uses fictional programs and illustrative percentages. Dates move with the current Pacific date. Run `uv run python -m pytest -q` for application and import tests.

## Connect a development Supabase project

1. Apply `supabase/migrations/001_public_catalog.sql` and then `supabase/migrations/002_program_publication.sql` once in the project's SQL editor. Use a fresh project. The migrations create two public tables and one private table. Keep trajectory_private outside the exposed API schemas.
2. Copy `.env.example` to `.env`. Set `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` locally. Set `TRAJECTORY_MODE=supabase` and restart Streamlit. Keep credentials out of Git. No service role key is needed.
3. Follow the [offline import guide](data-pipeline/README.md) to generate draft or publication SQL. Test with fictional programs first. An empty project shows an empty state. Connection errors never switch the app to demo data.

## Publication rules

- `guide_programs` holds one row per program code, guide year and application route. Use multiple domain labels in the same array. Enter the reviewed opening and deadline independently. Leave unknown dates null. Published programs require a review cutoff. An unverified entry also requires explicit allow_unverified approval. Verified entries appear from verified_on. Listings disappear after the earlier of the deadline and review cutoff, using Pacific dates. The app selects 2027.
- `trajectory_private.cohorts` holds only the distinct student count and approval decision by university and major. Consolidate campuses, include every qualifying admission and deduplicate each combination offline. The pilot permits Georgia Tech and Purdue University. Withhold approval until privacy and reuse reviews are complete.
- `guide_pathways` holds activity percentages. Public reads require publication, cohort approval and at least five distinct students. Reducing the count or withdrawing approval hides the group. The database enforces the threshold using the supplied count. It cannot verify offline deduplication.

Keep individual records, evidence links and personal information outside the database. Publish only reviewed summaries and official program URLs. Public results can be copied. The app uses explicit column lists because the anonymous role cannot read internal fields.

## Database tests

In an empty disposable PostgreSQL database with roles `anon` and `authenticated`, run both migrations in order as owner, then `supabase/tests/access.sql`. The test inserts fictional rows, switches roles, checks publication rules and rolls back its fixtures. It does not require a live Supabase project.

The earlier design references and private research remain outside the app under ignored local directories. The application does not run migrations or import data on startup.
