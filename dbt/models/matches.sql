-- Jobs that fit me

select *
from {{ ref('ads') }}
where swedish != 'required'
    and level != 'senior'
    and (country = 'Sweden' or in_english)  -- jobs abroad must be written in English
    and regexp_matches(title, '\b(data|analytics|machine learning|ml|ai)\b', 'i')

