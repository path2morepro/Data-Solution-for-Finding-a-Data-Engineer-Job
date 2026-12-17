-- D4: every ad ends up in clean_ads or bad_ads
-- Only a warning: the jobs in the email are still right
{{ config(severity='warn') }}

select ad_id
from {{ all_sources('raw_ads') }}
where ad_id is not null
    and ad_id not in (select ad_id from {{ all_sources('clean_ads') }})
    and ad_id not in (select ad_id from {{ all_sources('bad_ads') }} where ad_id is not null)
