"""
Custom template tags for verbatim output.

Django has no built-in ``{% raw %}`` / ``{% endraw %}`` block tag (those are a
Jinja2 feature). The project's ``readme_content.html`` templates wrap their
contents in ``{% raw %}``...``{% endraw %}`` so Django template syntax such as
``{{ }}`` is displayed literally instead of being interpreted. This tag library
provides that functionality for the Django template engine.

Usage::

    {% load raw_tags %}
    {% raw %}
    {{ this_is_not_rendered }}
    {% endraw %}
"""

from django import template
from django.template.base import TokenType

register = template.Library()


class RawNode(template.Node):
    """A node that renders its stored source text verbatim."""

    def __init__(self, text):
        self.text = text

    def render(self, context):
        return self.text


@register.tag("raw")
def do_raw(parser, token):
    """Parse tokens until ``{% endraw %}`` and emit them as literal text."""
    text_parts = []
    while True:
        if not parser.tokens:
            raise template.TemplateSyntaxError(
                "unclosed tag 'raw' — missing {% endraw %}"
            )
        next_token = parser.next_token()
        if (
            next_token.token_type == TokenType.BLOCK
            and next_token.contents.strip() == "endraw"
        ):
            break
        if next_token.token_type == TokenType.BLOCK:
            text_parts.append("{% %s %}" % next_token.contents)
        elif next_token.token_type == TokenType.VAR:
            text_parts.append("{{ %s }}" % next_token.contents)
        elif next_token.token_type == TokenType.COMMENT:
            text_parts.append("{# %s #}" % next_token.contents)
        else:
            text_parts.append(next_token.contents)
    return RawNode("".join(text_parts))


@register.filter
def get_item(dictionary, key):
    """Dictionary lookup by a variable key (Django templates cannot call
    ``{{ dict.get(key, default) }}`` directly)."""
    if isinstance(dictionary, dict):
        return dictionary.get(key, "")
    return ""
