select *
from {{ ref('jobtech_raw_ads') }}
where ad_id is null
    or title is null
    or company is null
    or published_at is null
    or link is null
