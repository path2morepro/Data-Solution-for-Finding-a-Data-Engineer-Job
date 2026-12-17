-- Label each ad: does it need Swedish, and which level is it
-- End up with a well-defined table

select
    source,
    ad_id,
    title,
    company,
    city,
    country,
    published_at,
    deadline,
    link,
    ad_text,
    first_seen,
    -- Trace: Both empty, recognize languages -> swedish: swedish preferred
    -- Trace: Only "Swedish" will be in the schema
    case  -- the first rule that fits wins, so the order matters
        when must_have_languages like '%Svenska%' then 'required'
        when nice_to_have_languages like '%Svenska%' then 'preferred'
        -- Both lists are empty: look for Swedish letters in the text
        when country = 'Sweden'
            and coalesce(must_have_languages, '[]') = '[]'
            and coalesce(nice_to_have_languages, '[]') = '[]'
            and regexp_matches(ad_text, '[åäö]', 'i') then 'preferred'
        else 'not_mentioned'
    end as swedish,
    -- English ads have 2% or more of these words, other languages almost none
    len(regexp_extract_all(ad_text, '\b(the|and|you|with)\b', 0, 'i'))
        > 0.01 * len(regexp_extract_all(ad_text, '\w+')) as in_english,
    case
        when regexp_matches(title, '\b(senior|lead)\b', 'i') then 'senior'
        when regexp_matches(title, '\b(intern|internship|praktikant)\b', 'i') then 'intern'
        when regexp_matches(title, '\b(junior|early career|trainee|graduate)\b', 'i') then 'junior'
        else 'unclear'
    end as level
from {{ ref('clean_ads') }}
