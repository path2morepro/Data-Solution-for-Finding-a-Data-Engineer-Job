-- D3: at most 10% of the rows are bad, more means the API has probably changed
-- Only a warning: the good rows are still fine
{{ config(severity='warn') }}

select 'too many bad rows' as problem
where (select count(*) from {{ all_sources('bad_ads') }})
    > 0.1 * (select count(*) from {{ all_sources('raw_ads') }})
