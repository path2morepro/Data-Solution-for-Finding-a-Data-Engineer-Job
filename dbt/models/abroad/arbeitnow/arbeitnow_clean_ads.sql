-- Keep one row per ad
-- End up with a clean job ads table

select
    *,
    min(file_date) over (partition by ad_id) as first_seen
from {{ ref('arbeitnow_raw_ads') }}
where ad_id is not null
    and title is not null
    and company is not null
    and published_at is not null
    and link is not null
-- The same ad can be in several files: keep the newest
qualify row_number() over (partition by ad_id order by file_date desc) = 1


