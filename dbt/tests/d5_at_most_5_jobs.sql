-- D5: the email never has more than 5 jobs

select count(*) as jobs
from {{ ref('matches') }}
having count(*) > 5
