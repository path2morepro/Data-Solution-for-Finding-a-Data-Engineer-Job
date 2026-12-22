-- Only words with one space between and around them: "BI-utvecklare (Lund)" = " BI utvecklare Lund "
-- So ' word ' is only found as a whole word. + and # stay, or "C++" and "C#" would both be "c"
{% macro clean_words(text) %}
    (' ' || trim(regexp_replace(coalesce({{ text }}, ''), '[^\pL\pN+#]+', ' ', 'g')) || ' ')
{% endmacro %}
