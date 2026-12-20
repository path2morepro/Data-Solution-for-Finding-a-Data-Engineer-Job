-- D5: at most 5 jobs in each user's email

select user_id, count(*) as jobs
from {{ ref('matches') }}
group by user_id
having count(*) > 5
