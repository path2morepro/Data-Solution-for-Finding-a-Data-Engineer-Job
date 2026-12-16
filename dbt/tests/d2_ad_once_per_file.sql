-- D2: the same ad is only once in each file

select ad_id, file_date
from {{ ref('raw_ads') }}
where ad_id is not null
group by ad_id, file_date
having count(*) > 1
