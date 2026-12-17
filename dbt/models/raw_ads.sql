-- All sources in one table. The columns must have the same names in every source.

select * from {{ ref('jobtech_ads') }}
union all by name
select * from {{ ref('arbeitnow_ads') }}
union all by name
select * from {{ ref('greenhouse_ads') }}
