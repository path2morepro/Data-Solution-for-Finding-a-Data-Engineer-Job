-- Rules for jobs abroad, shared by Arbeitnow and Greenhouse

-- English ads have 2% or more of these words, other languages almost none
{% macro in_english() %}
    len(regexp_extract_all(ad_text, '\b(the|and|you|with)\b', 0, 'i'))
        > 0.01 * len(regexp_extract_all(ad_text, '\w+'))
{% endmacro %}

-- The first rule that fits wins
{% macro abroad_level() %}
    case
        when regexp_matches(title, '\b(intern|internship)\b', 'i') then 'intern'
        when regexp_matches(title, '\b(junior|early career|trainee|graduate)\b', 'i') then 'junior'
        when regexp_matches(title, '\b(senior|lead|staff|principal|head|director|manager|architect)\b', 'i') then 'senior'
        -- "3+ years", "3-5 years of experience": collect all first numbers, the highest one counts
        when list_max(regexp_extract_all(
            ad_text,
            '\b(\d{1,2})\s*(?:(?:-|–|to)\s*\d{1,2}\s*)?(?:\+\s*years?|years?\W+(?:\w+\W+){0,5}experience)',
            1, 'i'
        )::int[]) >= 3 then 'senior'
        else 'unclear'
    end
{% endmacro %}
