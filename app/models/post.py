from datetime import datetime

from ..extensions import db
from .associations import post_tags


class Post(db.Model):
    __tablename__ = "posts"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(250), nullable=False)
    slug = db.Column(db.String(255), unique=True, nullable=False)
    body = db.Column(db.Text, nullable=False)
    summary = db.Column(db.String(600))
    seo_title = db.Column(db.String(255))
    read_time = db.Column(db.Integer)
    status = db.Column(db.String(20), default="draft")
    project_status = db.Column(db.String(20), default="idea")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    author = db.relationship("User", back_populates="posts")
    comments = db.relationship("Comment", backref="post", lazy="dynamic", cascade="all, delete-orphan")
    tags = db.relationship("Tag", secondary=post_tags, backref=db.backref("posts", lazy="dynamic"))

    def estimate_read_time(self) -> None:
        words = len(self.body.split())
        self.read_time = max(1, words // 200)

    def __repr__(self) -> str:
        return f"<Post {self.title}>"
