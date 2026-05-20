from __future__ import annotations

import json
from datetime import datetime

from flask import current_app
from flask_login import UserMixin
from itsdangerous import URLSafeTimedSerializer as Serializer
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from .associations import bookmarks, followers, likes
from .notification import Notification


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    name = db.Column(db.String(100))
    password_hash = db.Column(db.String(128), nullable=False)

    bio = db.Column(db.String(250))
    twitter_url = db.Column(db.String(255))
    instagram_url = db.Column(db.String(255))
    youtube_url = db.Column(db.String(255))
    linkedin_url = db.Column(db.String(255))

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    posts = db.relationship("Post", back_populates="author", lazy="dynamic", cascade="all, delete-orphan")
    comments = db.relationship("Comment", backref="author", lazy="dynamic", cascade="all, delete-orphan")
    notifications = db.relationship(
        "Notification", backref="user", lazy="dynamic", cascade="all, delete-orphan"
    )

    liked_posts = db.relationship(
        "Post",
        secondary=likes,
        backref=db.backref("liked_by", lazy="dynamic"),
        lazy="dynamic",
    )
    bookmarked_posts = db.relationship(
        "Post",
        secondary=bookmarks,
        backref=db.backref("bookmarked_by", lazy="dynamic"),
        lazy="dynamic",
    )
    followed = db.relationship(
        "User",
        secondary=followers,
        primaryjoin=(followers.c.follower_id == id),
        secondaryjoin=(followers.c.followed_id == id),
        backref=db.backref("followers", lazy="dynamic"),
        lazy="dynamic",
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<User {self.email}>"

    def get_reset_password_token(self) -> str:
        s = Serializer(current_app.config["SECRET_KEY"])
        return s.dumps({"user_id": self.id})

    @staticmethod
    def verify_reset_password_token(token: str, expires_in: int = 3600) -> User | None:
        s = Serializer(current_app.config["SECRET_KEY"])
        try:
            data = s.loads(token, max_age=expires_in)
        except Exception:
            return None
        return db.session.get(User, data["user_id"])

    def add_notification(self, name: str, data: dict) -> Notification:
        n = Notification(name=name, payload_json=json.dumps(data), user=self)
        db.session.add(n)
        return n

    def unread_notification_count(self) -> int:
        return Notification.query.filter_by(user=self, is_read=False).count()

    def follow(self, user: User) -> None:
        if not self.is_following(user):
            self.followed.append(user)

    def unfollow(self, user: User) -> None:
        if self.is_following(user):
            self.followed.remove(user)

    def is_following(self, user: User) -> bool:
        return self.followed.filter(followers.c.followed_id == user.id).count() > 0

    def followed_posts(self):
        from .post import Post

        return (
            Post.query.join(followers, followers.c.followed_id == Post.author_id)
            .filter(followers.c.follower_id == self.id)
            .order_by(Post.created_at.desc())
        )
