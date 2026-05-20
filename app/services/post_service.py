from __future__ import annotations

from flask import current_app
from flask_login import current_user

from ..extensions import db
from ..models import Comment, Post, User
from ..repositories import get_post_repository, get_tag_repository
from ..utils.slug import generate_unique_slug
from .ai_service import get_ai_service
from .email_service import get_email_service


class PostService:
    def __init__(self) -> None:
        self._posts = get_post_repository()
        self._tags = get_tag_repository()
        self._ai = get_ai_service()

    def _apply_ai_metadata(self, post: Post) -> None:
        ai = self._ai.generate_summary_and_seo(post.body)
        post.summary = ai.get("summary") or ""
        if ai.get("seo_titles"):
            post.seo_title = ai["seo_titles"][0]

    def create(
        self,
        author: User,
        title: str,
        body: str,
        status: str,
        project_status: str,
        tags_string: str | None,
    ) -> Post:
        post = Post(
            title=title,
            body=body,
            status=status,
            project_status=project_status,
            author=author,
        )
        post.slug = generate_unique_slug(title)
        post.estimate_read_time()
        self._apply_ai_metadata(post)
        post.tags = self._tags.resolve_tags_from_string(tags_string)
        self._posts.add(post)
        self._posts.commit()
        return post

    def update(
        self,
        post: Post,
        title: str,
        body: str,
        status: str,
        project_status: str,
        tags_string: str | None,
    ) -> Post:
        old_title = post.title
        post.title = title
        post.body = body
        post.status = status
        post.project_status = project_status
        if not post.slug or old_title != title:
            post.slug = generate_unique_slug(title)
        post.estimate_read_time()
        self._apply_ai_metadata(post)
        post.tags = self._tags.resolve_tags_from_string(tags_string)
        self._posts.commit()
        return post

    def delete(self, post: Post) -> None:
        self._posts.delete(post)
        self._posts.commit()

    def add_comment(self, post: Post, author: User, body: str) -> Comment:
        comment = Comment(body=body, author=author, post=post)
        db.session.add(comment)
        db.session.commit()
        if post.author != author:
            post.author.add_notification(
                "new_comment",
                {
                    "post_slug": post.slug,
                    "post_title": post.title,
                    "actor_name": author.name,
                },
            )
            db.session.commit()
        return comment

    def toggle_like(self, post: Post, user: User) -> bool:
        """True = liked, False = unliked."""
        if post in user.liked_posts:
            user.liked_posts.remove(post)
            liked = False
        else:
            user.liked_posts.append(post)
            liked = True
            if post.author != user:
                post.author.add_notification(
                    "new_like",
                    {
                        "post_slug": post.slug,
                        "post_title": post.title,
                        "actor_name": user.name,
                    },
                )
        db.session.commit()
        return liked

    def toggle_bookmark(self, post: Post, user: User) -> bool:
        if post in user.bookmarked_posts:
            user.bookmarked_posts.remove(post)
            bookmarked = False
        else:
            user.bookmarked_posts.append(post)
            bookmarked = True
        db.session.commit()
        return bookmarked

    def schedule_post_emails(self, app, post: Post, author_email: str, post_url: str) -> None:
        from threading import Thread

        Thread(
            target=get_email_service().notify_post_created,
            args=(app, post.id, author_email, post_url),
        ).start()

    def user_can_edit(self, post: Post, user: User) -> bool:
        return post.author_id == user.id


def get_post_service() -> PostService:
    return PostService()
