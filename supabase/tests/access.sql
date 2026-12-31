-- Run as the database owner in an empty disposable database after the migration.
begin;
insert into trajectory_private.cohorts values
 ('Georgia Tech','CS',5,true), ('Georgia Tech','Math',4,true),
 ('Purdue University','CS',12,false);
insert into public.guide_pathways values
 ('Georgia Tech','CS','Research',60,true), ('Georgia Tech','CS','Sports',40,false),
 ('Georgia Tech','Math','Research',75,true), ('Purdue University','CS','Research',50,true);

insert into public.guide_programs
(program_code,guide_year,name,provider,domains,duration,requirements,website,
 verified_on,review_until,deadline,published)
select code,2027,code,'Example',array['Engineering','Computing'],'2 weeks','Essay',
 'https://example.org',current_date-20,current_date+expiry,current_date+due,visible
from (values ('open',10,7,true),('draft',10,7,false),('stale',-5,7,true),
 ('closed',10,-5,true),('pending',10,null,true)) as t(code,expiry,due,visible);

insert into public.guide_programs
(program_code,guide_year,name,provider,domains,duration,requirements,website,
 allow_unverified,review_until,deadline,published)
select code,2027,code,'Example',array['Engineering'],'2 weeks','Essay',
 'https://example.org',true,current_date+expiry,current_date+due,visible
from (values ('opt-in',10,7,true),('unreleased',10,7,false),
 ('expired',-5,7,true),('past',10,-5,true)) as t(code,expiry,due,visible);

set local role anon;
do $$
begin
  if (select array_agg(name order by name) from public.guide_programs)
     is distinct from array['open','opt-in','pending'] then raise exception 'program visibility'; end if;
  if (select array_agg(major || activity) from public.guide_pathways)
     is distinct from array['CSResearch'] then raise exception 'cohort visibility'; end if;
  if exists(select 1 from public.guide_pathways where university='Purdue University')
     then raise exception 'unapproved university'; end if;
  begin
    perform distinct_students from trajectory_private.cohorts;
    raise exception 'private count exposed';
  exception when insufficient_privilege then null; end;
  begin
    perform verified_on from public.guide_programs;
    raise exception 'review metadata exposed';
  exception when insufficient_privilege then null; end;
  begin
    update public.guide_programs set published=true;
    raise exception 'anonymous write';
  exception when insufficient_privilege then null; end;
end $$;
reset role;
update trajectory_private.cohorts set distinct_students=4 where major='CS';
set local role anon;
do $$
begin
  if exists(select 1 from public.guide_pathways) then raise exception 'threshold regression'; end if;
end $$;
rollback;
