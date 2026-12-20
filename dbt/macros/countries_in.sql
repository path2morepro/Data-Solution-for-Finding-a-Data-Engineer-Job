-- Abroad, the location is free text, like "Berlin; London". Find every country in it with seeds/countries.csv
-- Gives one row per job that has a country: ad_id, countries
{% macro countries_in(jobs) %}
    (
        select jobs.ad_id, list_sort(list_distinct(list(countries.country))) as countries
        from {{ jobs }} as jobs
        join {{ ref('countries') }} as countries
            on contains(' ' || lower(regexp_replace(jobs.city, '[^\pL\pN]+', ' ', 'g')) || ' ', ' ' || countries.word || ' ')
        group by jobs.ad_id
    )
{% endmacro %}
