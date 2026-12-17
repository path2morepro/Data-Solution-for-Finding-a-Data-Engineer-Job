-- D5: the email never has more than 10 jobs a day

select first_seen
from {{ ref('matches') }}
group by first_seen
having count(*) > 10
