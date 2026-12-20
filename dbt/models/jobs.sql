-- Every job from all sources in one table, the same for all users

with all_jobs as (
    select * from {{ ref('swe_jobs') }}
    union all by name
    select * from {{ ref('arbeitnow_jobs') }}
    union all by name
    select * from {{ ref('greenhouse_jobs') }}
)

select
    * exclude (remote),
    case when list_contains(countries, 'sweden') then 'Sweden' else 'abroad' end as area,
    -- Remote: the source says so (JobTech, Arbeitnow), or the location or title does (all, also Greenhouse)
    coalesce(remote, false)
        or regexp_matches(coalesce(city, '') || ' ' || title, '\bremote\b', 'i') as remote
from all_jobs
