"""Markdown → güvenli HTML dönüşümü."""
from __future__ import annotations

import bleach
from markdown import markdown

ALLOWED_TAGS = bleach.sanitizer.ALLOWED_TAGS.union({
    "p", "pre", "span", "h1", "h2", "h3", "h4", "h5", "h6",
    "img", "blockquote", "code", "ul", "ol", "li", "strong", "em", "iframe",
})

ALLOWED_ATTRIBUTES = {
    **bleach.sanitizer.ALLOWED_ATTRIBUTES,
    "img": ["src", "alt", "title"],
    "a": ["href", "title", "rel"],
    "iframe": [
        "src", "width", "height", "frameborder", "allow",
        "allowfullscreen", "title", "sandbox",
    ],
}


def render_markdown_to_html(md_text: str) -> str:
    html = markdown(md_text, extensions=["fenced_code", "codehilite"])
    return bleach.clean(html, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRIBUTES, strip=True)
