-- D8: every profile can be used. A warning, so one bad profile doesn't stop the other emails.
{{ config(severity='warn') }}

with users as (select * from {{ ref('user') }})

select user_id, 'user_id twice' as problem from users group by user_id having count(*) > 1
union all
select user_id, 'no email' from users where email is null
union all
select user_id, 'no job title or skill' from users where coalesce(len(titles), 0) + coalesce(len(skills), 0) = 0
union all
select user_id, 'intern and senior together' from users where list_contains(levels, 'intern') and list_contains(levels, 'senior')
union all
select user_id, 'unknown level: ' || level
from (select user_id, unnest(levels) as level from users)
where level not in ('intern', 'junior', 'unclear', 'senior')
union all
select user_id, 'unknown country: ' || country
from (select user_id, unnest(countries) as country from users)
where country not in (select country from {{ ref('countries') }})
