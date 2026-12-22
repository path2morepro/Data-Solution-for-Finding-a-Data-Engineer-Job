-- Every user's profile: one JSON file per user in the private tracking container
-- The files use long names, the tables short ones
select
    user_id,
    email,
    job_titles as titles,
    skills,  -- optional: rare words like "Ansys", for jobs with many different titles
    levels,
    swedish,
    languages,
    preferred_countries_outside_sweden as countries
from read_json('{{ raw_path("tracking/users/*.json") }}',
    columns = {user_id: 'text', email: 'text', job_titles: 'text[]', skills: 'text[]', levels: 'text[]', swedish: 'boolean',
               languages: 'text[]', preferred_countries_outside_sweden: 'text[]'})
