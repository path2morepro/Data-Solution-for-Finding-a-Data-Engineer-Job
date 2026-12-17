-- D1: today's file exists and has ads
-- Every test in this folder looks for problems: 0 rows = pass

-- Trace: The problom is I haven't checked this folder
-- Trace: Next time when I have to design test by myself
select 'no ads fetched today' as problem
where not exists (select * from {{ all_sources('raw_ads') }} where file_date = current_date)
