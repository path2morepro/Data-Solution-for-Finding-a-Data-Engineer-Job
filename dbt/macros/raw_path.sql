-- Where to read the files: Azure normally, the fake files in CI (dbt build --target ci)
{% macro raw_path(path) -%}
    {%- if target.name == 'ci' -%} ../tests/fixtures/{{ path }}
    {%- else -%} azure://{{ path }}
    {%- endif -%}
{%- endmacro %}
