-- D2: the same ad is only once in each file
-- Only a warning: clean_ads removes the second one anyway
{{ config(severity='warn') }}

select ad_id, file_date
from {{ all_sources('raw_ads') }}
where ad_id is not null
group by ad_id, file_date
having count(*) > 1
