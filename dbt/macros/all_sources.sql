-- The same step of every source in one table, for the data tests
-- all_sources('raw_ads') = jobtech_raw_ads + arbeitnow_raw_ads + greenhouse_raw_ads
{% macro all_sources(step) %}
    (
        select ad_id, file_date from {{ ref('jobtech_' ~ step) }}
        union all
        select ad_id, file_date from {{ ref('arbeitnow_' ~ step) }}
        union all
        select ad_id, file_date from {{ ref('greenhouse_' ~ step) }}
    )
{% endmacro %}
