-- Every job from Greenhouse that all users can read: in English, no German needed.
-- Each user's own rules are in user_jobs.sql

with with_level as (
    select *, {{ abroad_level() }} as level  -- the rules are in macros/abroad_rules.sql
    from {{ ref('greenhouse_clean_ads') }}
    where not regexp_matches(coalesce(ad_text, ''), '\b(german)\b', 'i')
        and {{ in_english() }}
)

select with_level.*, coalesce(found.countries, []) as countries  -- [] = unknown, no user gets it
from with_level
left join {{ countries_in('with_level') }} as found using (ad_id)  -- macros/countries_in.sql
