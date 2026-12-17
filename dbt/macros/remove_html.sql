-- Turn HTML into plain text: "&lt;p&gt;Hello&lt;/p&gt;" or "<p>Hello</p>" -> "Hello"
-- Trace: what's for?
{% macro remove_html(text) %}
    regexp_replace(replace(replace({{ text }}, '&lt;', '<'), '&gt;', '>'), '<[^>]+>|&\w+;', ' ', 'g')
{% endmacro %}
