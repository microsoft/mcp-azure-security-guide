{% for path in paths %}
=== "{{ path.label }}"

    {{ path.question }}

{% for step in path.steps %}
    {{ loop.index }}. [{{ step.title }}]({{ step.href }}) · {{ step.minutes }}-minute read
{% endfor %}

    [{{ path.end.label }}]({{ path.end.href }}){ .md-button .md-button--primary }

{% endfor %}
