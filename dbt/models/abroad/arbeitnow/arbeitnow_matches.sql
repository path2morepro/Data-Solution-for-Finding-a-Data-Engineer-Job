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

select *
from entry_level
where level != 'senior'
    and regexp_matches(title, '\b(data|analytics|machine learning|ml|ai)\b', 'i')
