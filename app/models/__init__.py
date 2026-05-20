"""
ORM modelleri — Alembic ve `from app.models import User` uyumluluğu için tek giriş noktası.
"""
from .associations import bookmarks, followers, likes, post_tags
from .comment import Comment
from .notification import Notification
from .post import Post
from .tag import Tag
from .user import User

__all__ = [
    "User",
    "Post",
    "Comment",
    "Tag",
    "Notification",
    "likes",
    "bookmarks",
    "followers",
    "post_tags",
]
