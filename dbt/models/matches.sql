-- Jobs that fit me
-- Trace: It's the last step of transformation
-- Trace: My plan is, based on their requirements weigh them in a new schema
-- Trace: Return the first 10 jobs

-- Trace: My rules will be
-- for area: sweden at first, germany and netherland next, portugal works (Germany only in Arbeitnow, no country in Greenhouse)
-- for languages: Swedish preferred, if more strict, bye
-- for experience: intern/trainee then junior, other full-time jobs are all npc
-- for companies: mainly filter what I can't apply, government service, national defence, ...

--Trace: more detail (for claude, you basically can check the code according to this)
-- there must be swedish jobs in everyday's post, set it as no job
-- for countries beyond sweden: junior only, use description to determine
-- as above use description + title to determine the experience level
-- forbidden companies (they forbid me) can start with a list in my profile
-- low coupling design, it could be changed frequently
-- high performance: avoid processing the ads I don't need at very begining

-- All jobs that passed the filters
with all_jobs as (
    select 'Sweden' as area, * from {{ ref('swe_matches') }}
    union all by name
    select 'abroad' as area, * from {{ ref('arbeitnow_matches') }}
    union all by name
    select 'abroad' as area, * from {{ ref('greenhouse_matches') }}
),

-- Give each job a place among the new jobs of that day
ranked as (
    select
        *,
        row_number() over (
            partition by first_seen
            order by
                area = 'Sweden' desc,  -- Swedish jobs first
                case level when 'intern' then 1 when 'junior' then 2 else 3 end,
                published_at desc      -- then the freshest
        ) as place
    from all_jobs
)

select
    first_seen, place, area, source, ad_id, title, company, city,
    level, published_at, deadline, link
from ranked
-- At most 10 Swedish jobs. Jobs abroad only fill up to 5.
where place <= case when area = 'Sweden' then 10 else 5 end
