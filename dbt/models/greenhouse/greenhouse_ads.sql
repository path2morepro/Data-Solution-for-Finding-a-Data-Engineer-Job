-- Give the Greenhouse ads the same columns as the JobTech ads

with ads as (
    select
        unnest(hits) as ad,
        cast(parse_filename(filename, true) as date) as file_date
    from read_json('azure://raw/greenhouse/*.json', columns = {hits: 'JSON[]'}, filename = true)
)

select
    'greenhouse' as source,
    'greenhouse-' || (ad ->> '$.id') as ad_id,  -- so two sources can't share an id
    ad ->> '$.title' as title,
    ad ->> '$.company_name' as company,
    ad ->> '$.location.name' as city,
    null as country,  -- the API only gives a free text location
    cast(ad ->> '$.first_published' as timestamptz)::timestamp as published_at,
    cast(ad ->> '$.application_deadline' as timestamptz)::timestamp as deadline,
    ad ->> '$.absolute_url' as link,
    {{ remove_html("ad ->> '$.content'") }} as ad_text,
    null as must_have_languages,
    null as nice_to_have_languages,
    file_date
from ads
