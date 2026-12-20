-- D9: every job abroad with a place has a country. If not, add its city to seeds/countries.csv
{{ config(severity='warn') }}

with abroad as (
    select ad_id, city, countries from {{ ref('arbeitnow_jobs') }}
    union all
    select ad_id, city, countries from {{ ref('greenhouse_jobs') }}
)

select ad_id, city
from abroad
where len(countries) = 0
    and trim(coalesce(city, '')) != ''           -- no place given: nothing to add
    and not regexp_matches(city, 'remote', 'i')  -- "Remote" is no country
