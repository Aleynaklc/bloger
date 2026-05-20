from __future__ import annotations

from datetime import datetime, timedelta

from flask_sqlalchemy.pagination import Pagination
from sqlalchemy import func

from ..extensions import db
from ..models import Comment, Post, likes
from .base import BaseRepository


class PostRepository(BaseRepository):
    def get_by_id(self, post_id: int) -> Post | None:
        return self.session.get(Post, post_id)

    def get_published_by_slug(self, slug: str) -> Post | None:
        return Post.query.filter_by(slug=slug, status="published").first()

    def paginate_published(
        self, page: int = 1, per_page: int = 10, query: str = ""
    ) -> Pagination:
        q = Post.query.filter_by(status="published")
        if query:
            pattern = f"%{query}%"
            q = q.filter(Post.title.ilike(pattern) | Post.body.ilike(pattern))
        return q.order_by(Post.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )

    def paginate_by_author(
        self, author_id: int, page: int = 1, per_page: int = 10
    ) -> Pagination:
        return (
            Post.query.filter_by(author_id=author_id, status="published")
            .order_by(Post.created_at.desc())
            .paginate(page=page, per_page=per_page, error_out=False)
        )

    def paginate_by_tag(
        self, tag, page: int = 1, per_page: int = 10
    ) -> Pagination:
        return (
            tag.posts.filter_by(status="published")
            .order_by(Post.created_at.desc())
            .paginate(page=page, per_page=per_page, error_out=False)
        )

    def slug_exists(self, slug: str) -> bool:
        return Post.query.filter_by(slug=slug).first() is not None

    def add(self, post: Post) -> Post:
        self.session.add(post)
        return post

    def delete(self, post: Post) -> None:
        self.session.delete(post)

    def commit(self) -> None:
        self.session.commit()

    def get_trending(self, days: int = 7) -> list[Post]:
        since_date = datetime.utcnow() - timedelta(days=days)
        likes_count_sub = (
            self.session.query(
                likes.c.post_id, func.count(likes.c.user_id).label("num_likes")
            )
            .group_by(likes.c.post_id)
            .subquery()
        )
        comments_count_sub = (
            self.session.query(
                Comment.post_id, func.count(Comment.id).label("num_comments")
            )
            .group_by(Comment.post_id)
            .subquery()
        )
        score_expression = (
            func.coalesce(likes_count_sub.c.num_likes, 0)
            + func.coalesce(comments_count_sub.c.num_comments, 0) * 2
        ).label("trending_score")

        trending_query = (
            self.session.query(Post, score_expression)
            .outerjoin(likes_count_sub, Post.id == likes_count_sub.c.post_id)
            .outerjoin(comments_count_sub, Post.id == comments_count_sub.c.post_id)
            .filter(Post.status == "published", Post.created_at >= since_date)
            .order_by(score_expression.desc())
        )
        rows = trending_query.all()
        for post, score in rows:
            post.trending_score = score if score is not None else 0
        return [post for post, _ in rows]


def get_post_repository() -> PostRepository:
    return PostRepository(db)
