-- The filter: every job that one user can take. One row per user and job.
-- The ranking is in matches.sql

-- The words of each job, cleaned once for all users
with job_words as (
    select
        *,
        lower({{ clean_words('title') }}) as title_words,
        {{ clean_words("title || ' ' || coalesce(main_text, ad_text, '')") }} as main_words,  -- abroad has no main_text
        {{ clean_words("title || ' ' || coalesce(ad_text, '')") }} as all_words
    from {{ ref('jobs') }}
),

-- Can the user get this job? And is it the right kind of job?
checked as (
    select
        users.user_id,
        users.levels as user_levels,
        jobs.* exclude (title_words, main_words, all_words),
        -- Title: every word of one of the user's titles is a word in the job title
        coalesce(list_bool_or(list_transform(users.titles, lambda title:
            list_bool_and(list_transform(string_split(trim(lower({{ clean_words('title') }})), ' '), lambda word:
                contains(title_words, ' ' || word || ' '))))), false) as title_fits,
        -- Skills: one is enough, so they should be rare words. Written exactly as in the profile: "FEM", not "fem" (five)
        coalesce(list_bool_or(list_transform(users.skills, lambda skill:
            contains(main_words, {{ clean_words('skill') }}))), false) as skill_needed,
        coalesce(list_bool_or(list_transform(users.skills, lambda skill:
            contains(all_words, {{ clean_words('skill') }}))), false) as skill_mentioned
    from job_words as jobs
    join {{ ref('user') }} as users
        -- Level: one of the user's levels. "unclear" is for everyone, because the ad doesn't say
        on (jobs.level = 'unclear' or list_contains(users.levels, jobs.level))
        -- Without Swedish: no job that requires Swedish, and no job that needs Swedish citizenship
        and (users.swedish
            or (coalesce(jobs.swedish, '') != 'required' and not coalesce(jobs.needs_citizenship, false)))
        -- Country: Sweden for everyone, abroad only the user's countries, and never the UK
        and (jobs.area = 'Sweden'
            or list_has_any(list_filter(jobs.countries, lambda country: country != 'united kingdom'), users.countries))
        -- No remote jobs, for everyone
        and not coalesce(jobs.remote, false)
)

select
    * exclude (title_fits, skill_needed, skill_mentioned),
    case  -- the best match first, matches.sql sorts by this
        when title_fits then 1
        when skill_needed then 2
        else 3  -- the skill is only a plus
    end as match_rank
from checked
where title_fits or skill_mentioned
