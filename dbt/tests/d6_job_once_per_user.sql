-- D6: no job is twice in one user's email

select user_id, ad_id
from {{ ref('matches') }}
group by user_id, ad_id
having count(*) > 1
