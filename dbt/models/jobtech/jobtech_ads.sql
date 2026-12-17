-- Pick the fields we need from the raw files
-- Ends up with raw_ads
-- Because masterialized is configured in dbt_project.yml to preserve the query result
-- This configuration is available globally

-- All the testable code is commented starting with "Question:"

with ads as (
    select
        unnest(hits) as ad,  -- one row per ad instead of one row per file
        -- Trace: unnest(hits) used to separate the array into a few rows (each element will become one row), ad is the name of the element
        -- Trace: because here we read from files so there might be a few ads together
        cast(parse_filename(filename, true) as date) as file_date
        -- Trace: cast is used to transform the data type
        -- Trace: the filename is the name of json file, convert it as date and name this field as file_date
    from read_json('azure://raw/*.json', columns = {hits: 'JSON[]'}, filename = true)
)
-- Trace: it has become a table but not been stored yet

select
    'jobtech' as source,
    ad ->> '$.id' as ad_id,
    -- Question: I think it's unique globally, so same job could have a ids, but at this moment no need to test it
    -- Trace: ad is a column in ads
    -- Trace: ->> read from json, return the text, -> return json as well, namely with "" on
    -- Trace: The return text will be the value of ad_id
    ad ->> '$.headline' as title,
    -- Question: This API is clean data source, but in the future title must be defined by the skills
    ad ->> '$.employer.name' as company,
    ad ->> '$.workplace_address.municipality' as city,
    'Sweden' as country,
    -- Question: If we gonna extend it to Europe-wide, probably country should be another field, but not now
    cast(ad ->> '$.publication_date' as timestamp) as published_at,
    -- Trace: format transformation
    cast(ad ->> '$.application_deadline' as timestamp) as deadline,
    ad ->> '$.webpage_url' as link,
    ad ->> '$.description.text' as ad_text,
    ad ->> '$.must_have.languages' as must_have_languages,
    ad ->> '$.nice_to_have.languages' as nice_to_have_languages,
    file_date
from ads

-- todo: more schema needs to be loaded
-- workexperience
-- skills: "skills" might be empty field, if so we need to extract from text
-- available: a few cases are unavailable jobs: citizenship required, and also FOI, Saab, försvarsmakten, no chance for me. 