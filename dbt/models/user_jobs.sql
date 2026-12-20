-- The filter: every job that one user can take. One row per user and job.
-- The ranking is in matches.sql

select users.user_id, users.levels as user_levels, jobs.*
from {{ ref('jobs') }} as jobs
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
    -- Title: every word of one of the user's titles is a word in the job title
    and list_bool_or(list_transform(users.titles, lambda title:
        list_bool_and(list_transform(string_split(lower(trim(title)), ' '), lambda word:
            contains(' ' || lower(regexp_replace(jobs.title, '[^\pL\pN]+', ' ', 'g')) || ' ', ' ' || word || ' ')))))
