-- Every Swedish job, with what the filter needs: level, Swedish, citizenship.
-- Each user's own rules are in user_jobs.sql

-- Trace: Custermized filtering, combine the logic from matches and ads

-- Trace: filter for non-swedish 
-- Trace: exclude the "not4u" companies, it's a static table listing government like försäkringkässan or swedish citizen only
-- Words for the Swedish rule. Only a sentence with "svensk" or "swedish" in it is read.
{% set plus_words = 'meriterande|\\bplus\\b|advantage|beneficial|preferred|fördel|inget krav|inte .*krav|not required|not a requirement|behöver .*inte|your first language' %}
{% set need_words = 'tal och skrift|tal som skrift|flytande|fluent|fluency|obehindra|kunskaper i svenska|goda? (svenska|kunskaper|förmåga)|mycket god|kommunic|uttrycka|professionell|krav|krävs|required|proficien|språk:|behärskar|talar|skriver|native|spoken|written|swedish skills|swedish language' %}
{% set skip_words = 'ansökan|ansöker|\\bcv\\b|personligt brev|översatt|examensbevis|betyg|meritförteckning|forskningsplan|introduktionsbrev|uppsatsen|application|medborgarskap|citizenship' %}
{% set plus_headings = 'meriter|nice to have|nice-to-have|desirable|bonus|plus|add value|merit|fördel|önskvärd|good to have|preferred' %}

-- Words for the citizenship rule. "kan komma att säkerhetsprövas" is in every KTH and Uppsala ad, so a maybe doesn't count
{% set citizenship_words = 'medborgarskap|citizenship|säkerhetsklass|säkerhetspr[öo]v|security vetting|security clearance|försvarssekretess' %}
{% set maybe_words = '\\bkan\\b|\\bmay\\b|vissa|en del av|i förekommande fall|om så|i dessa fall|\\bvid säkerhetsprövning|if so|möjlighet|erfarenhet|experience|work permit|arbetstillstånd|\\bange\\b|only for' %}

with real_chances as(
    select
        *,
        -- these employers need Swedish citizenship or a security check
        exists(
            select 1 -- Trace: the content doesn't matter, so write 1
            from {{ref ('not4u')}} as not4u
            where lower(trim(not4u.company))  == lower(trim(ads.company)) -- Trace: trim the "space" in the beginning and end
        ) as in_not4u,
        -- English ads have 2% or more of these words, other languages almost none
        len(regexp_extract_all(ad_text, '\b(the|and|you|with)\b', 0, 'i'))
            > 0.01 * len(regexp_extract_all(ad_text, '\w+')) as in_english
    from {{ ref('jobtech_clean_ads')}} as ads
),

-- The ad text line by line. A short line without a full stop is a heading, like "Meriterande"
ad_lines as (
    select
        ad_id,
        n,
        trim(line) as line,
        length(trim(line)) between 1 and 59
            and not regexp_matches(trim(line), '[.,]$')
            and not regexp_matches(line, 'svensk|swedish', 'i') as is_heading
    from real_chances, unnest(string_split(ad_text, chr(10))) with ordinality as lines(line, n)
),

-- Each line knows if it is under a "nice to have" heading
ad_parts as (
    select
        *,
        bool_or(is_heading and regexp_matches(line, '{{ plus_headings }}', 'i'))
            over (partition by ad_id, part) as under_plus_heading
    from (select *, sum(is_heading::int) over (partition by ad_id order by n) as part from ad_lines)
),

-- The lines cut into sentences
ad_sentences as (
    select ad_id, under_plus_heading, unnest(regexp_split_to_array(line, '[.!?•·]\s+')) as sentence
    from ad_parts
),

-- What each sentence about Swedish says
swedish_sentences as (
    select
        ad_id,
        case
            when under_plus_heading or regexp_matches(sentence, '{{ plus_words }}', 'i') then 'preferred'
            when regexp_matches(sentence, '{{ need_words }}', 'i') then 'required'
        end as says
    from ad_sentences
    where regexp_matches(sentence, 'svensk|swedish', 'i')
        and not regexp_matches(sentence, '{{ skip_words }}', 'i')  -- company names have no language words, so they never fit
),

-- One answer per ad: required beats preferred
swedish_in_text as (
    select
        ad_id,
        case
            when bool_or(says = 'required') then 'required'
            when bool_or(says = 'preferred') then 'preferred'
        end as swedish_in_text
    from swedish_sentences
    group by ad_id
),

-- Ads that surely need citizenship or a security check
citizenship_in_text as (
    select distinct ad_id
    from ad_sentences
    where regexp_matches(sentence, '{{ citizenship_words }}', 'i')
        and not regexp_matches(sentence, '{{ maybe_words }}', 'i')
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
        -- an employer on the not4u list, or the ad text says so
        in_not4u or citizenship_in_text.ad_id is not null as needs_citizenship,
        coalesce(workplace_model ilike '%distans%', false) as remote,  -- "Distansarbete" = remote
        ['sweden'] as countries,
        -- Trace: Both empty, recognize languages -> swedish: swedish preferred
        -- Trace: Only "Swedish" will be in the schema
        case  -- the first rule that fits wins, so the order matters
            when must_have_languages like '%Svenska%' then 'required'
            when swedish_in_text = 'required' then 'required'
            when nice_to_have_languages like '%Svenska%' or swedish_in_text = 'preferred' then 'preferred'
            -- Swedish isn't mentioned, but the ad is written in Swedish: still shown
            -- (not Swedish letters: "Malmö" in an English ad would fit)
            when not in_english then 'preferred'
            else 'not_mentioned'
        end as swedish,
        in_english,
        case
            when regexp_matches(title, '\b(senior|lead)\b', 'i') then 'senior'
            when regexp_matches(title, '\b(intern|internship|praktikant)\b', 'i') then 'intern'
            when regexp_matches(title, '\b(junior|early career|trainee|graduate)\b', 'i') then 'junior'
            else 'unclear'
        end as level,
        'jobtech' as source
    from real_chances
    left join swedish_in_text using (ad_id)
    left join citizenship_in_text using (ad_id)
),

-- Trace: filter for not fluent swedish && fresh graduate && expected job titles
select * from after_trans
