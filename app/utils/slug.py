"""Slug ve okuma süresi yardımcıları."""
from __future__ import annotations

from slugify import slugify

from ..models import Post
from ..repositories import get_post_repository


def generate_unique_slug(title: str) -> str:
    repo = get_post_repository()
    base = slugify(title)[:220] or "post"
    slug = base
    index = 1
    while repo.slug_exists(slug):
        slug = f"{base}-{index}"
        index += 1
    return slug


def estimate_read_time(text: str) -> int:
    return max(1, len(text.split()) // 200)
