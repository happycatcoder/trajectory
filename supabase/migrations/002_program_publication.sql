begin;
-- Publication without verification requires explicit consent for each row.
alter table public.guide_programs
  add column if not exists allow_unverified boolean not null default false;
alter table public.guide_programs
  drop constraint if exists guide_programs_check2,
  drop constraint if exists guide_programs_publication_window;
alter table public.guide_programs
  add constraint guide_programs_publication_window check (
    not published or (review_until is not null and (verified_on is not null or allow_unverified))
  );

alter policy published_programs on public.guide_programs using (
  published
  and (now() at time zone 'America/Los_Angeles')::date <= review_until
  and (verified_on <= (now() at time zone 'America/Los_Angeles')::date
       or (verified_on is null and allow_unverified))
  and (deadline is null or deadline >= (now() at time zone 'America/Los_Angeles')::date)
);
commit;
