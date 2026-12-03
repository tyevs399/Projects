from django import template
from django.templatetags.static import static


register = template.Library()


@register.filter
def image_src(value):
    if isinstance(value, str) and value.startswith(('https://', 'http://')):
        return value
    return static(value)
