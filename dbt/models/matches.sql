-- The jobs to send in the next email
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

-- Only jobs found since the last email, still open, and not sent before
to_send as (
    select *
    from all_jobs
    where first_seen > {{ today() }} - {{ var('days_back') }}  -- normally 1 = only today
        and (deadline is null or deadline >= {{ today() }})
        and not exists (
            select 1
            from {{ ref('sent_jobs') }} as sent
            where sent.ad_id = all_jobs.ad_id
        )
),

-- Put all days together and give each job a place
ranked as (
    select
        *,
        row_number() over (
            order by
                area = 'Sweden' desc,  -- Swedish jobs first
                case level when 'intern' then 1 when 'junior' then 2 else 3 end,
                published_at desc      -- then the freshest
        ) as place
    from to_send
)

select
    place, area, source, ad_id, title, company, city,
    level, published_at, first_seen, deadline, link, ad_text
from ranked
where place <= 5  -- so jobs abroad only fill up what Sweden leaves
