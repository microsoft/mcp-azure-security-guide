{#- Markdown, so each service is a heading that search and the table of contents can reach. Data text is escaped by hand: Markdown partials are not autoescaped. -#}
{% from "labels.html" import service_categories %}
{% for group in groups %}
## {{ service_categories[group.category] }}

{% for service in group.services %}
<section class="g-service" markdown>

### {{ service.name | md_escape }} { #{{ service.id }} .g-service__title }

<p class="g-service__meta"><a href="{{ service.url | e }}">Product documentation</a>{% if service.aliases %} · Also called {{ service.aliases | join(", ") | e }}{% endif %}</p>

{% if service.risks or service.pages %}
<p class="g-service__pages" data-search-exclude>Covered on: {% for chip in service.risks %}{% include "chip.html" %} {% endfor %}{% for page in service.pages %}<a href="{{ page.href | e }}">{{ page.title | e }}</a>{% if not loop.last %}, {% endif %}{% endfor %}</p>

{% endif %}
{% if service.capabilities %}
<ul class="g-service__capabilities" data-search-exclude>
{% for cap in service.capabilities %}
<li><span class="g-cap__name">{{ cap.name | e }}</span> {% with badge = cap.badge %}{% include "badge.html" %}{% endwith %}{% if cap.note %} <small class="g-service__note">{{ cap.note | e }}</small>{% endif %}</li>
{% endfor %}
</ul>

{% endif %}
</section>

{% endfor %}
{% endfor %}