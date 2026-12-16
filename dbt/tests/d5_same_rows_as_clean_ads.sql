-- D5: labelling keeps every ad

select 'different number of rows' as problem
where (select count(*) from {{ ref('ads') }}) != (select count(*) from {{ ref('clean_ads') }})
