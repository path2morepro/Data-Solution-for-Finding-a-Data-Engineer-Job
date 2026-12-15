-- Jobs that fit me

select *
from {{ ref('ads') }}
where language = 'english_enough'
    and level != 'senior'
    and regexp_matches(title, '\b(data|analytics|machine learning|ml|ai)\b', 'i')
