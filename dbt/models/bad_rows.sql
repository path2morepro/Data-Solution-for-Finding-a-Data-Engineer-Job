-- Set aside ads that miss something important

select *
from {{ ref('raw_ads') }}
where ad_id is null
    or title is null
    or company is null
    or published_at is null
    or link is null
-- Trace: I though clena_ads.sql has filtered, why once again here
