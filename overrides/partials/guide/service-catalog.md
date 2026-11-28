{% from "labels.html" import service_categories %}
{% for group in groups %}
## {{ service_categories[group.category] }}

{% for service in group.services %}
<section class="g-service" markdown>

### {{ (service.name[:1] | upper ~ service.name[1:]) | md_escape }} { #{{ service.id }} .g-service__title }

<p class="g-service__meta"><a href="{{ service.url | e }}">Microsoft documentation</a>{% if service.aliases %} · Also called {{ service.aliases | join(", ") | e }}{% endif %}</p>

{% if service.risks or service.pages %}
<div class="g-service__pages" data-search-exclude>
<p class="g-service__risks">Covered in:{% for chip in service.risks %} {% include "chip.html" %}{% endfor %}</p>
{% if service.pages %}
<p>{% for page in service.pages %}<a href="{{ page.href | e }}">{{ page.title | e }}</a>{% if not loop.last %}, {% endif %}{% endfor %}</p>
{% endif %}
</div>

{% endif %}
{% if service.capabilities %}
<ul class="g-service__capabilities" data-search-exclude>
{% for cap in service.capabilities %}
<li><a class="g-cap__name" href="{{ cap.source | e }}">{{ cap.name | e }}</a> {% with badge = cap.badge %}{% include "badge.html" %}{% endwith %}{% if cap.note %} <small class="g-service__note">{{ cap.note | e }}</small>{% endif %}</li>
{% endfor %}
</ul>

{% endif %}
</section>

{% endfor %}
{% endfor %}