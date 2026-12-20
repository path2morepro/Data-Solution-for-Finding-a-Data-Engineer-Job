-- Trace: this api is only for Germany I guess
with ads as (
    select
        unnest(hits) as ad,
        cast(parse_filename(filename, true) as date) as file_date
    from read_json('{{ raw_path("raw/arbeitnow/*.json") }}', columns = {hits: 'JSON[]'}, filename = true)
),

select
    -- Trace: no id needed in this case
    'arbeitnow' as source,
    'arbeitnow-' || (ad ->> '$.slug') as ad_id,  -- the next files use it to remove duplicates
    ad ->> '$.title' as title,
    ad ->> '$.company_name' as company,
    ad ->> '$.location' as city,
    to_timestamp(cast(ad ->> '$.created_at' as bigint))::timestamp as published_at,
    ad ->> '$.url' as link,
    cast(ad ->> '$.remote' as boolean) as remote,
    {{ remove_html("ad ->> '$.description'") }} as ad_text,
    file_date
from ads
