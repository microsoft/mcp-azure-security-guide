{#- Markdown, so each title is a heading with the incident id, a permalink, and a table of contents entry. Data text is escaped by hand: Markdown partials are not autoescaped. -#}
{% from "labels.html" import incident_kinds, evidence_labels %}
{% for incident in incidents %}
<article class="g-incident g-incident--{{ incident.kind }}" markdown>

### {{ incident.title | md_escape }} { #{{ incident.id }} .g-incident__title }

<p class="g-incident__meta"><time datetime="{{ incident.date }}">{{ incident.date }}</time> · <span>{{ incident_kinds[incident.kind] }}</span> · <span>{{ evidence_labels[incident.evidence] | capitalize }}</span>{% for chip in incident.risks %} {% include "chip.html" %}{% endfor %}</p>

<p class="g-incident__summary">{{ incident.summary | e }}</p>

{% if incident.controls %}
<p class="g-incident__controls" data-search-exclude><span class="g-incident__label">Azure controls:</span> {% for cap in incident.controls %}{% include "cap.html" %}{% if not loop.last %} {% endif %}{% endfor %}</p>

{% endif %}
<ul class="g-incident__sources">
{% for source in incident.sources %}
<li><a href="{{ source.url | e }}">{{ source.label | e }}</a></li>
{% endfor %}
</ul>

</article>

{% endfor %}