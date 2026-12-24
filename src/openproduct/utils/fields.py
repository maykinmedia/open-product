import re

from django import forms
from django.contrib.postgres.fields import ArrayField
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import QuerySet
from django.utils.encoding import smart_str
from django.utils.translation import gettext_lazy as _

from django_prosemirror.fields import ProsemirrorFieldDocument
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from markdown_it import MarkdownIt
from markdown_it.rules_core import StateCore
from markdown_it.token import Token
from markdownify import MarkdownConverter
from rest_framework import serializers


class ChoiceArrayField(ArrayField):
    def formfield(self, **kwargs):
        defaults = {
            "form_class": forms.MultipleChoiceField,
            "widget": forms.CheckboxSelectMultiple,
            "choices": self.base_field.choices,
        }
        defaults.update(kwargs)
        return super(ArrayField, self).formfield(**defaults)


@extend_schema_field(OpenApiTypes.UUID)
class UUIDRelatedField(serializers.RelatedField):
    """
    A read-write field that represents the target of the relationship
    by a unique 'uuid' attribute.
    """

    default_error_messages = {
        "does_not_exist": _("Object with uuid={value} does not exist."),
        "invalid": _("Invalid value."),
    }

    def to_internal_value(self, data):
        queryset = self.get_queryset()
        assert isinstance(queryset, QuerySet)
        try:
            return queryset.get(**{"uuid": data})
        except ObjectDoesNotExist:
            self.fail("does_not_exist", value=smart_str(data))
        except (TypeError, ValueError):
            self.fail("invalid")

    def to_representation(self, value):
        return getattr(value, "uuid")


class JSONObjectField(serializers.JSONField):
    """
    JSONField that is documented as `type: object` in the api spec instead of `any`.

    Used for all model JSONFields in ModelSerializers (see `UtilsConfig.ready`). The
    schema comes from `JSONObjectFieldExtension` in `openproduct.utils.spectacular`;
    subclass `SerializerJSONFieldExtension` there to give a specific field its own schema.
    """


_INLINE_TAGS = "strong|b|em|i|a|code|u|s|del|strike"
_SPACE_BETWEEN_INLINE_TAGS = re.compile(
    rf"(</(?:{_INLINE_TAGS})>)\s+(?=<(?:{_INLINE_TAGS})[\s>])"
)
_UNESCAPED_PIPE = re.compile(r"(?<!\\)\|")

# Punctuation at the end and unbalanced parentheses are not part of the url.
_BARE_URL = re.compile(
    r"""
    (?<![\w/@.:-])
    (?:
        (?:https?://|www\.)
        (?:\([^\s<>"()]*\)|[^\s<>"()])*
        (?:\([^\s<>"()]*\)|[^\s<>"()?!.,:;*_~'])
        |
        [\w.+-]+@[\w-]+(?:\.[\w-]+)+
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


def _split_bare_urls(text: str) -> list[Token]:
    tokens: list[Token] = []
    position = 0
    for match in _BARE_URL.finditer(text):
        url = match.group()
        if "://" in url:
            href = url
        elif url.lower().startswith("www."):
            href = f"https://{url}"
        else:
            href = f"mailto:{url}"

        tokens += [
            Token("text", "", 0, content=text[position : match.start()]),
            Token("link_open", "a", 1, attrs={"href": href}),
            Token("text", "", 0, content=url),
            Token("link_close", "a", -1),
        ]
        position = match.end()
    return [*tokens, Token("text", "", 0, content=text[position:])]


def _link_bare_urls(state: StateCore) -> None:
    """
    Turn urls and email addresses in plain text into links.

    The linkify option of markdown-it is not used because it skips urls with escaped
    characters, while the previous editor (wysimark) escapes all punctuation:
    `https\\:\\/\\/example\\.com`.
    """
    for block in state.tokens:
        if block.type != "inline":
            continue

        children: list[Token] = []
        link_depth = 0
        for token in block.children or []:
            if token.type == "html_inline":
                if re.match(r"<a[\s>]", token.content, re.IGNORECASE):
                    link_depth += 1
                elif re.match(r"</a\s*>", token.content, re.IGNORECASE):
                    link_depth -= 1
            elif token.type in ("link_open", "link_close"):
                link_depth += token.nesting

            if token.type == "text" and link_depth <= 0:
                children += _split_bare_urls(token.content)
            else:
                children.append(token)
        block.children = children


# Raw html is needed for `<u>` and complex tables. Tags that are not in the prosemirror
# schema are dropped when the html is converted to a prosemirror document.
_markdown_parser = MarkdownIt("commonmark", {"html": True}).enable(
    ["table", "strikethrough"]
)
# Urls are validated by prosemirror when the html is converted.
_markdown_parser.validateLink = lambda url: True
_markdown_parser.core.ruler.after("text_join", "link_bare_urls", _link_bare_urls)


def markdown_to_html(markdown: str) -> str:
    """Convert markdown to html that can be converted to a prosemirror document."""
    html = _markdown_parser.render(markdown)
    # The newline before the closing fence is not part of the code.
    html = html.replace("\n</code></pre>", "</code></pre>")
    # The prosemirror library drops text that only consists of whitespace, which turns
    # `**a** *b*` into `ab`. It keeps text that is already in its own internal text
    # element.
    return _SPACE_BETWEEN_INLINE_TAGS.sub(r"\1<lxmltext> </lxmltext>", html)


class _ProsemirrorMarkdownConverter(MarkdownConverter):
    """Converts the html of a prosemirror document to markdown."""

    class Options(MarkdownConverter.Options):
        bullets = "-"
        escape_misc = True
        heading_style = "atx"
        newline_style = "backslash"

    def convert_u(self, el, text, parent_tags):
        return f"<u>{text}</u>" if text else ""

    def convert_br(self, el, text, parent_tags):
        # Headings and table cells have to stay on a single line.
        if "_inline" in parent_tags:
            return "<br>"
        return super().convert_br(el, text, parent_tags)

    def convert_pre(self, el, text, parent_tags):
        code = el.get_text()
        longest_backticks = max(map(len, re.findall("`+", code)), default=0)
        fence = "`" * max(3, longest_backticks + 1)
        return f"\n\n{fence}\n{code}\n{fence}\n\n"

    def convert_td(self, el, text, parent_tags):
        return super().convert_td(
            el, _UNESCAPED_PIPE.sub(r"\\|", text.strip()), parent_tags
        )

    def convert_th(self, el, text, parent_tags):
        return super().convert_th(
            el, _UNESCAPED_PIPE.sub(r"\\|", text.strip()), parent_tags
        )

    def convert_table(self, el, text, parent_tags):
        if self._is_markdown_table(el):
            return super().convert_table(el, text, parent_tags)

        # A blank line would end the html block.
        html = str(el).replace("\n", "&#10;")
        return f"\n\n{html}\n\n"

    @staticmethod
    def _is_markdown_table(table) -> bool:
        """
        Markdown tables need exactly one header row and only support inline content.
        """
        for index, row in enumerate(table.find_all("tr")):
            for cell in row.find_all(["td", "th"], recursive=False):
                if (
                    cell.name != ("th" if index == 0 else "td")
                    or cell.get("colspan", "1") != "1"
                    or cell.get("rowspan", "1") != "1"
                    or [child.name for child in cell.children] != ["p"]
                ):
                    return False
        return True


def prosemirror_to_markdown(document: ProsemirrorFieldDocument) -> str:
    if not document:
        return ""
    return _ProsemirrorMarkdownConverter().convert(document.html).strip("\n")


class MarkdownProsemirrorField(serializers.CharField):
    """
    Exposes a `ProsemirrorModelField` as (GitHub flavored) markdown.

    All default prosemirror nodes and marks are supported. Underlined text and tables
    that can't be expressed in markdown (e.g. with merged cells) are represented as html.
    Content that is not in the prosemirror schema (e.g. images) is dropped.
    """

    def __init__(self, **kwargs):
        # Leading whitespace is significant in markdown (indented code blocks).
        kwargs.setdefault("trim_whitespace", False)
        super().__init__(**kwargs)

    def to_internal_value(self, data) -> str:
        """Return html, which `ProsemirrorModelField` converts when it is assigned."""
        return markdown_to_html(super().to_internal_value(data))

    def to_representation(self, value: ProsemirrorFieldDocument) -> str:
        return prosemirror_to_markdown(value)
