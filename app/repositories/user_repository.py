from __future__ import annotations

from sqlalchemy import func

from ..extensions import db
from ..models import Comment, Post, User, likes
from .base import BaseRepository


class UserRepository(BaseRepository):
    def get_by_id(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return User.query.filter_by(email=email).first()

    def email_exists(self, email: str) -> bool:
        return User.query.filter_by(email=email).first() is not None

    def add(self, user: User) -> User:
        self.session.add(user)
        return user

    def commit(self) -> None:
        self.session.commit()

    def get_leaderboard(self) -> list[User]:
        likes_sub = (
            self.session.query(
                likes.c.post_id, func.count(likes.c.user_id).label("likes_count")
            )
            .group_by(likes.c.post_id)
            .subquery()
        )
        comments_sub = (
            self.session.query(
                Comment.post_id, func.count(Comment.id).label("comments_count")
            )
            .group_by(Comment.post_id)
            .subquery()
        )
        score_expression = func.sum(
            func.coalesce(likes_sub.c.likes_count, 0)
            + func.coalesce(comments_sub.c.comments_count, 0) * 2
        )
        query = (
            self.session.query(
                User,
                score_expression.label("total_score"),
                func.count(Post.id).label("total_posts"),
            )
            .join(Post, User.id == Post.author_id)
            .outerjoin(likes_sub, Post.id == likes_sub.c.post_id)
            .outerjoin(comments_sub, Post.id == comments_sub.c.post_id)
            .filter(Post.status == "published")
            .group_by(User.id)
            .order_by(score_expression.desc(), func.count(Post.id).desc())
        )
        results = query.all()
        for user, score, posts_count in results:
            user.total_score = score if score is not None else 0
            user.total_posts = posts_count
        return [user for user, _, _ in results]


def get_user_repository() -> UserRepository:
    return UserRepository(db)
