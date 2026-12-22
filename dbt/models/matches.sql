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

-- Every job a user can take (the filter is in user_jobs.sql)
-- Only jobs found since the last email, still open, and not sent to this user before
with to_send as (
    select *
    from {{ ref('user_jobs') }} as jobs
    where first_seen > {{ today() }} - {{ var('days_back') }}  -- normally 1 = only today
        and (deadline is null or deadline >= {{ today() }})
        and not exists (
            select 1
            from {{ ref('sent_jobs') }} as sent
            where sent.ad_id = jobs.ad_id
                and (sent.user_id = jobs.user_id or sent.user_id is null)  -- files from before users count for everyone
        )
),

-- Put all days together and give each job a place, for each user
ranked as (
    select
        *,
        row_number() over (
            partition by user_id
            order by
                area = 'Sweden' desc,  -- Swedish jobs first
                match_rank,            -- the title fits, then a skill is needed, then a skill is a plus
                coalesce(list_position(user_levels, level), 99),  -- the order of levels in the profile, unclear last
                published_at desc      -- then the freshest
        ) as place
    from to_send
)

select
    user_id, place, area, source, ad_id, title, company, city,
    level, published_at, first_seen, deadline, link, ad_text
from ranked
where place <= 5  -- so jobs abroad only fill up what Sweden leaves
