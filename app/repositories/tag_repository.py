from __future__ import annotations

from slugify import slugify

from ..extensions import db
from ..models import Tag
from .base import BaseRepository


class TagRepository(BaseRepository):
    def resolve_tags_from_string(self, tags_string: str | None) -> list[Tag]:
        if not tags_string:
            return []
        tags: list[Tag] = []
        for name in (t.strip() for t in tags_string.split(",") if t.strip()):
            slug = slugify(name)[:50]
            tag = Tag.query.filter_by(slug=slug).first()
            if not tag:
                tag = Tag(name=name, slug=slug)
                self.session.add(tag)
            tags.append(tag)
        return tags

    def get_by_slug(self, slug: str) -> Tag | None:
        return Tag.query.filter_by(slug=slug).first()


def get_tag_repository() -> TagRepository:
    return TagRepository(db)
