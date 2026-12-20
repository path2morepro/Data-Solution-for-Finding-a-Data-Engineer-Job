-- Every job from Arbeitnow that all users can read: in English, no German needed.
-- Each user's own rules are in user_jobs.sql

-- Trace: well I actually don't need to write this in a separate file
-- Trace: but just in case my "user" speak german, so it's easy to maintain
-- Trace: they'd better can

-- Trace: basically exlude "german required" and non-entry-level jobs
with no_german as (
    select *
    from {{ ref('arbeitnow_clean_ads') }}
    where not regexp_matches(coalesce(ad_text, ''), '\b(german)\b', 'i')
        and {{ in_english() }}
),

entry_level as (
    select *, {{ abroad_level() }} as level  -- the rules are in macros/abroad_rules.sql
    from no_german
)

select entry_level.*, coalesce(found.countries, []) as countries  -- [] = unknown, no user gets it
from entry_level
left join {{ countries_in('entry_level') }} as found using (ad_id)  -- not only Germany: also London, Paris, Bern...

