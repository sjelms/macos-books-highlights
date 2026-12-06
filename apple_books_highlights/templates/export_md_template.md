---
title: {{ metadata.title | yaml_string }}
year: {{ metadata.year }}
{% for author in metadata.authors %}author-{{ loop.index }}: {{ ('[[' ~ author ~ ']]') | yaml_string }}
{% endfor %}
citation-key: {{ ('[[@' ~ metadata.citation_key ~ ']]') | yaml_string }}
aliases:
  - {{ metadata.short_title | yaml_string }}
book-id: {{ metadata.asset_id | yaml_string }}
highlights: {{ annotations|length }}
type: {{ ('[[@' ~ metadata.entry_type ~ ']]') | yaml_string }}
tags:
{% for tag in tags %}  - {{ tag | yaml_string }}
{% endfor %}
creation: {{ creation_date }}
modified: {{ modified_date }}
---

## Highlights for [[@{{ metadata.citation_key }}]] on [[@{{ metadata.citation_key }}|{{ creation_date_short }}]]

{% for annotation in annotations %}
<!-- an_id: {{ annotation.annotation_id }} -->
- {{ annotation.highlight }}
{% if annotation.chapter %}> chapter:  `{{ annotation.chapter }}`
{% endif %}> tags: {{ annotation.tag | default('#general-ab') }}
{% if annotation.note %}

>[!memo]
> {{ annotation.note }}
{% endif %}


{% endfor %}

