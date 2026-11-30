{% from "labels.html" import incident_kinds, evidence_labels %}
{% for incident in incidents %}
<article class="g-incident g-incident--{{ incident.kind }}" markdown>

### {{ incident.title | md_escape }} { #{{ incident.id }} .g-incident__title }

<p class="g-incident__meta"><time datetime="{{ incident.date }}">{{ incident.date }}</time>{% if incident.kind != "research" %} ·&nbsp;<span>{{ incident_kinds[incident.kind] }}</span>{% endif %} ·&nbsp;<span>{{ evidence_labels[incident.evidence] | capitalize }}</span></p>

<ul class="g-incident__risks">
{% for chip in incident.risks %}
<li>{% include "chip.html" %}</li>
{% endfor %}
</ul>

<p class="g-incident__summary">{{ incident.summary | e }}</p>

{% if incident.controls %}
<div class="g-incident__controls" data-search-exclude>
<p class="g-incident__label">Azure mitigations:</p>
<ul>
{% for cap in incident.controls %}
<li>{% include "cap.html" %}</li>
{% endfor %}
</ul>
</div>

{% endif %}
<ul class="g-incident__sources">
{% for source in incident.sources %}
<li><a href="{{ source.url | e }}">{{ source.label | e }}</a></li>
{% endfor %}
</ul>

</article>

{% endfor %}