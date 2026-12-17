-- Give the Arbeitnow ads the same columns as the JobTech ads

with ads as (
    select
        unnest(hits) as ad,
        cast(parse_filename(filename, true) as date) as file_date
    from read_json('azure://raw/arbeitnow/*.json', columns = {hits: 'JSON[]'}, filename = true)
)

select
    'arbeitnow' as source,
    'arbeitnow-' || (ad ->> '$.slug') as ad_id,  -- so two sources can't share an id
    ad ->> '$.title' as title,
    ad ->> '$.company_name' as company,
    ad ->> '$.location' as city,
    null as country,  -- the API only gives a free text location
    to_timestamp(cast(ad ->> '$.created_at' as bigint))::timestamp as published_at,
    cast(null as timestamp) as deadline,
    ad ->> '$.url' as link,
    {{ remove_html("ad ->> '$.description'") }} as ad_text,
    null as must_have_languages,
    null as nice_to_have_languages,
    file_date
from ads
