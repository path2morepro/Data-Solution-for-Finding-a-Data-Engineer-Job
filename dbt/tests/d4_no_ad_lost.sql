-- D4: every ad ends up in clean_ads or bad_rows

select ad_id
from {{ ref('raw_ads') }}
where ad_id is not null
    and ad_id not in (select ad_id from {{ ref('clean_ads') }})
    and ad_id not in (select ad_id from {{ ref('bad_rows') }} where ad_id is not null)
