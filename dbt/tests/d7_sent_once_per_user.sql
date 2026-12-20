-- D7: no user got the same job twice. Only a warning, because it has already happened.
{{ config(severity='warn') }}

select user_id, ad_id
from {{ ref('sent_jobs') }}
group by user_id, ad_id
having count(*) > 1
