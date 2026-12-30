begin;
-- One row per independently reviewed program, cycle and application route.
create table public.guide_programs (
  id bigint generated always as identity primary key,
  program_code text not null check (btrim(program_code) <> ''),
  guide_year integer not null check (guide_year >= 2027),
  route text not null default 'General' check (btrim(route) <> ''),
  unique (program_code, guide_year, route),
  name text not null check (btrim(name) <> ''),
  provider text not null check (btrim(provider) <> ''),
  domains text[] not null check (cardinality(domains)>0 and array_ndims(domains)=1
    and array_position(domains,null) is null and not ('' = any(domains))),
  duration text not null,
  requirements text not null,
  opens date,
  deadline date,
  website text not null check (website ~ '^https://[a-zA-Z0-9.-]+([/?#][^[:space:]]*)?$'),
  verified_on date,
  review_until date,
  published boolean not null default false,
  check (opens <= deadline),
  check (verified_on <= review_until),
  check (not published or (verified_on is not null and review_until is not null))
);
create index guide_dates on public.guide_programs(guide_year, deadline) where published;

-- The offline reviewer supplies deduplicated counts. No student records are stored.
create schema trajectory_private;
revoke all on schema trajectory_private from public, anon, authenticated;
create table trajectory_private.cohorts (
  university text not null check (university in ('Georgia Tech','Purdue University')),
  major text not null check (btrim(major) <> ''),
  distinct_students integer not null check (distinct_students >= 0),
  approved boolean not null default false,
  primary key (university, major)
);
revoke all on trajectory_private.cohorts from public, anon, authenticated;
alter table trajectory_private.cohorts enable row level security;

create function trajectory_private.eligible(school text, subject text) returns boolean
language sql stable security definer set search_path = ''
as $$
  select exists (
    select 1 from trajectory_private.cohorts
    where university=school and major=subject and approved and distinct_students>=5
  )
$$;
revoke all on function trajectory_private.eligible(text,text) from public, anon, authenticated;
grant execute on function trajectory_private.eligible(text,text) to anon;

create table public.guide_pathways (
  university text not null,
  major text not null,
  activity text not null check (btrim(activity) <> ''),
  percentage integer not null check (percentage between 0 and 100),
  published boolean not null default false,
  primary key (university, major, activity),
  foreign key (university, major) references trajectory_private.cohorts
);

alter table public.guide_programs enable row level security;
alter table public.guide_pathways enable row level security;
revoke all on public.guide_programs, public.guide_pathways from public, anon, authenticated;
grant select (id,guide_year,route,name,provider,domains,duration,requirements,opens,deadline,website)
  on public.guide_programs to anon;
grant select (university,major,activity,percentage) on public.guide_pathways to anon;
create policy published_programs on public.guide_programs for select to anon using (
  published and (now() at time zone 'America/Los_Angeles')::date between verified_on and review_until
  and (deadline is null or deadline >= (now() at time zone 'America/Los_Angeles')::date)
);
create policy published_pathways on public.guide_pathways for select to anon using (
  published and trajectory_private.eligible(university, major)
);
commit;
