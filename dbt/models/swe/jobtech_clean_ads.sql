-- Keep one row per ad
-- Trace: This one should perform general clean, not customerized filtering
-- End up with a clean job ads table

select
    *,
    min(file_date) over (partition by ad_id) as first_seen
    -- Trace: "over" means window function
    -- Trace: "parition by" just like "group by" but it keeps all the rows ("group by" aggregates)
    -- Trace: This line collect all the rows with same ad_id and add a new column "first_seen" for the group by the earlist date. 
from {{ ref('jobtech_raw_ads') }}
-- Trace: the dependencies are defined in this "ref()" way.
where ad_id is not null
    and title is not null
    and company is not null
    and published_at is not null
    and link is not null
    -- Trace: I guess there will be not null field from the result of this API
    -- Trace: If here it hits probably say I need to adjust the logic of matching 
-- The same ad can be in several files: keep the newest
qualify row_number() over (partition by ad_id order by file_date desc) = 1
-- Trace: "row_number()" will encode the group from "parition" by the order
-- Trace: "qualify row_number() ... = 1" only keep the first row this the group
-- Trace: remove the duplicate, only keep the latest ad
