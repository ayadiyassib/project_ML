"""
Minimal whitelist HTML sanitizer for the documentation module.

The Markdown sheets are stored in the repository, but they are rendered with
``|safe`` in the templates.  A strict allowlist keeps the rendering safe even if
a sheet is later edited by hand or generated from an external source, without
adding a third-party dependency (100% Python standard library).
"""

from __future__ import annotations

from html import escape
from html.parser import HTMLParser

# Structural and typographic tags produced by Python-Markdown (fenced_code,
# tables, toc, sane_lists) that the documentation layout actually needs.
ALLOWED_TAGS: frozenset[str] = frozenset(
    {
        "a",
        "b",
        "blockquote",
        "br",
        "code",
        "dd",
        "del",
        "div",
        "dl",
        "dt",
        "em",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "hr",
        "i",
        "img",
        "kbd",
        "li",
        "ol",
        "p",
        "pre",
        "s",
        "span",
        "strong",
        "sub",
        "summary",
        "sup",
        "table",
        "tbody",
        "td",
        "th",
        "thead",
        "tr",
        "u",
        "ul",
    }
)

# Tags whose *content* must also be discarded (not just the tag).
DROP_CONTENT_TAGS: frozenset[str] = frozenset(
    {"script", "style", "iframe", "object", "embed", "template", "noscript"}
)

VOID_TAGS: frozenset[str] = frozenset({"br", "hr", "img"})

ALLOWED_ATTRIBUTES: frozenset[str] = frozenset(
    {
        "alt",
        "class",
        "colspan",
        "height",
        "href",
        "id",
        "rel",
        "rowspan",
        "src",
        "target",
        "title",
        "width",
    }
)

SAFE_URL_SCHEMES: tuple[str, ...] = ("http://", "https://", "mailto:", "#", "/")


def _is_safe_url(value: str) -> bool:
    """Allow relative links and a small set of explicit schemes only."""
    candidate = (value or "").strip().lower()
    if not candidate:
        return False
    return candidate.startswith(SAFE_URL_SCHEMES)


class _Sanitizer(HTMLParser):
    """Collect a sanitized HTML fragment from the parser events."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._drop_depth = 0

    # -- helpers -------------------------------------------------------
    def _emit_start(self, tag: str, attrs) -> None:
        rendered: list[str] = []
        for name, value in attrs:
            name = (name or "").lower()
            if name not in ALLOWED_ATTRIBUTES:
                continue
            if name in {"href", "src"}:
                if not _is_safe_url(value or ""):
                    continue
            rendered.append(f' {name}="{escape(value or "", quote=True)}"')

        if tag in VOID_TAGS:
            self._parts.append(f"<{tag}{''.join(rendered)} />")
        else:
            self._parts.append(f"<{tag}{''.join(rendered)}>")

    # -- HTMLParser API ------------------------------------------------
    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in DROP_CONTENT_TAGS:
            self._drop_depth += 1
            return
        if self._drop_depth or tag not in ALLOWED_TAGS:
            return
        self._emit_start(tag, attrs)

    def handle_startendtag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if self._drop_depth or tag in DROP_CONTENT_TAGS or tag not in ALLOWED_TAGS:
            return
        self._emit_start(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in DROP_CONTENT_TAGS:
            self._drop_depth = max(0, self._drop_depth - 1)
            return
        if self._drop_depth or tag not in ALLOWED_TAGS or tag in VOID_TAGS:
            return
        self._parts.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if self._drop_depth or not data:
            return
        self._parts.append(escape(data, quote=False))

    def handle_comment(self, data: str) -> None:  # noqa: D401 - inherited signature
        """Drop comments entirely (they can hide conditional payloads)."""

    def get_html(self) -> str:
        return "".join(self._parts)


def sanitize_html(html: str) -> str:
    """Return ``html`` with only allowlisted tags and attributes."""
    parser = _Sanitizer()
    try:
        parser.feed(html)
        parser.close()
    except Exception:  # noqa: BLE001 - never break a documentation page
        return escape(html, quote=False)
    return parser.get_html()
