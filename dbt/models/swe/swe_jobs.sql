-- Every Swedish job, with what the filter needs: level, Swedish, citizenship.
-- Each user's own rules are in user_jobs.sql

-- Trace: Custermized filtering, combine the logic from matches and ads

-- Trace: filter for non-swedish 
-- Trace: exclude the "not4u" companies, it's a static table listing government like försäkringkässan or swedish citizen only
with real_chances as(
    select
        *,
        -- these employers need Swedish citizenship or a security check
        exists(
            select 1 -- Trace: the content doesn't matter, so write 1
            from {{ref ('not4u')}} as not4u
            where lower(trim(not4u.company))  == lower(trim(ads.company)) -- Trace: trim the "space" in the beginning and end
        ) as needs_citizenship
    from {{ ref('jobtech_clean_ads')}} as ads
),

-- Trace: the logic to determine whether they require swedish or prefer or don't
after_trans as (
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
        needs_citizenship,
        coalesce(workplace_model ilike '%distans%', false) as remote,  -- "Distansarbete" = remote
        ['sweden'] as countries,
        -- Trace: Both empty, recognize languages -> swedish: swedish preferred
        -- Trace: Only "Swedish" will be in the schema
        case  -- the first rule that fits wins, so the order matters
            when must_have_languages like '%Svenska%' then 'required'
            when nice_to_have_languages like '%Svenska%' then 'preferred'
            -- Both lists are empty: look for Swedish letters in the text
            when coalesce(must_have_languages, '[]') = '[]'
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
        end as level,
        'jobtech' as source
    from real_chances
),

-- Trace: filter for not fluent swedish && fresh graduate && expected job titles
select * from after_trans
