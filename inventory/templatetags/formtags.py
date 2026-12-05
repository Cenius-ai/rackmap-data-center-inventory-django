"""Template helpers: render a bound field with its accessibility wiring."""
from __future__ import annotations

from django import template

register = template.Library()


@register.inclusion_tag("partials/_field.html")
def render_field(field):
    return {"field": field}


@register.inclusion_tag("partials/_widget.html")
def render_widget(field):
    """Add aria-invalid / aria-describedby only when the field has errors."""
    if getattr(field, "errors", None):
        attrs = dict(field.field.widget.attrs)
        attrs["aria-invalid"] = "true"
        attrs["aria-describedby"] = f"{field.id_for_label}-error"
        field.field.widget.attrs = attrs
    return {"field": field}
