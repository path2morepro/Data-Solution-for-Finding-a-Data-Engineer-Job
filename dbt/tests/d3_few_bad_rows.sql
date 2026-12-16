-- D3: at most 10% of the rows are bad, more means the API has probably changed

select 'too many bad rows' as problem
where (select count(*) from {{ ref('bad_rows') }})
    > 0.1 * (select count(*) from {{ ref('raw_ads') }})
