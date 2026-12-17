-- Entry-level data jobs, written in English

with with_level as (
    select *, {{ abroad_level() }} as level  -- the rules are in macros/abroad_rules.sql
    from {{ ref('greenhouse_clean_ads') }}
    where not regexp_matches(coalesce(ad_text, ''), '\b(german)\b', 'i')
        and {{ in_english() }}
)

select *
from with_level
where level != 'senior'
    and regexp_matches(title, '\b(data|analytics|machine learning|ml|ai)\b', 'i')
