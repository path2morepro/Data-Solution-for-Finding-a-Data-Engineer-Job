-- Look for language clues in each ad
-- Trace: what does with clues as mean?

with clues as (
    select
        *,
        must_have_languages like '%Svenska%'
            or regexp_matches(ad_text, '(fluen|flytande|god|behärskar|obehindrat)[^.]{0,60}(swedish|svenska)', 'is')
            -- Trace: here 'is' mean 2 options: case-insensitive '.' can match newline characters too so that a match can span multiple lines
            as swedish_is_must,
        nice_to_have_languages like '%Svenska%'
            or regexp_matches(ad_text, '(meriterande|nice to have|add value).{0,300}(swedish|svenska)', 'is')
            as swedish_is_plus,
        ad_text like '% och %' and ad_text like '% att %' as written_in_swedish
    from {{ ref('clean_ads') }}
    -- Trace: explain this
)

-- Turn the clues into labels
select
    ad_id,
    title,
    company,
    city,
    published_at,
    deadline,
    link,
    ad_text,
    first_seen,
    case  -- the first rule that fits wins, so the order matters
        when swedish_is_must then 'swedish_required'
        when swedish_is_plus then 'english_enough'
        when written_in_swedish then 'swedish_required'
        else 'english_enough'
    end as language,
    case
        when regexp_matches(title, '\b(senior|lead)\b', 'i') then 'senior'
        when regexp_matches(title, '\b(intern|internship|praktikant)\b', 'i') then 'intern'
        when regexp_matches(title, '\b(junior|early career|trainee|graduate)\b', 'i') then 'junior'
        else 'unclear'
    end as level
from clues
