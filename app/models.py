# app/models.py
from datetime import datetime
from flask_login import UserMixin
from slugify import slugify  # pip install python-slugify
from .extensions import db
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import func
import time
import json
from itsdangerous import URLSafeTimedSerializer as Serializer
from flask import current_app

# Beğeni (Like) için ilişki tablosu
likes = db.Table('likes',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id', ondelete="CASCADE"), primary_key=True),
    db.Column('post_id', db.Integer, db.ForeignKey('posts.id', ondelete="CASCADE"), primary_key=True)
)

# Kaydetme (Bookmark) için ilişki tablosu
bookmarks = db.Table('bookmarks',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id', ondelete="CASCADE"), primary_key=True),
    db.Column('post_id', db.Integer, db.ForeignKey('posts.id', ondelete="CASCADE"), primary_key=True)
)

# Takip (Follow) için ilişki tablosu
followers = db.Table('followers',
    db.Column('follower_id', db.Integer, db.ForeignKey('users.id', ondelete="CASCADE"), primary_key=True),
    db.Column('followed_id', db.Integer, db.ForeignKey('users.id', ondelete="CASCADE"), primary_key=True)
)

# Etiket (Tag) için ilişki tablosu
post_tags = db.Table('post_tags',
    db.Column('tag_id', db.Integer, db.ForeignKey('tags.id', ondelete="CASCADE"), primary_key=True),
    db.Column('post_id', db.Integer, db.ForeignKey('posts.id', ondelete="CASCADE"), primary_key=True)
)

class Tag(db.Model):
    __tablename__ = "tags"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    slug = db.Column(db.String(50), unique=True, nullable=False)

    def __repr__(self):
        return f"<Tag {self.name}>"

class Notification(db.Model):
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete="CASCADE"), nullable=False)
    timestamp = db.Column(db.Float, index=True, default=time.time)
    payload_json = db.Column(db.Text)
    is_read = db.Column(db.Boolean, default=False)

    def get_payload(self):
        """Returns the payload data as a dictionary."""
        return json.loads(self.payload_json)

class Comment(db.Model):
    __tablename__ = "comments"
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False)

    def __repr__(self):
        return f"<Comment {self.id} on Post {self.post_id}>"

class User(db.Model,UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    name = db.Column(db.String(100))
    password_hash = db.Column(db.String(128), nullable=False)

    # Profil Bilgileri
    bio = db.Column(db.String(250))
    twitter_url = db.Column(db.String(255))
    instagram_url = db.Column(db.String(255))
    youtube_url = db.Column(db.String(255))
    linkedin_url = db.Column(db.String(255))

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    posts = db.relationship("Post", back_populates="author", lazy="dynamic", cascade="all, delete-orphan")
    comments = db.relationship("Comment", backref="author", lazy="dynamic", cascade="all, delete-orphan")
    notifications = db.relationship('Notification', backref='user', lazy='dynamic', cascade="all, delete-orphan")

    # Etkileşim İlişkileri
    liked_posts = db.relationship('Post', secondary=likes, backref=db.backref('liked_by', lazy='dynamic'), lazy='dynamic')
    bookmarked_posts = db.relationship('Post', secondary=bookmarks, backref=db.backref('bookmarked_by', lazy='dynamic'), lazy='dynamic')

    # Takip İlişkisi
    followed = db.relationship(
        'User', secondary=followers,
        primaryjoin=(followers.c.follower_id == id),
        secondaryjoin=(followers.c.followed_id == id),
        backref=db.backref('followers', lazy='dynamic'), lazy='dynamic'
    )

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.email}>"

    def get_reset_password_token(self):
        """Şifre sıfırlama için güvenli bir token üretir."""
        s = Serializer(current_app.config['SECRET_KEY'])
        return s.dumps({'user_id': self.id})

    @staticmethod
    def verify_reset_password_token(token, expires_in=3600):
        """Token'ı doğrular ve ilgili kullanıcıyı döndürür."""
        s = Serializer(current_app.config['SECRET_KEY'])
        try:
            data = s.loads(token, max_age=expires_in)
        except Exception:
            return None
        return User.query.get(data['user_id'])

    def add_notification(self, name, data):
        """Adds a new notification for the user."""
        # Eski benzer bildirimleri silmek yerine biriktirelim.
        n = Notification(name=name, payload_json=json.dumps(data), user=self)
        db.session.add(n)
        return n

    def unread_notification_count(self):
        """Returns the number of unread notifications for the user."""
        return Notification.query.filter_by(user=self, is_read=False).count()

    @classmethod
    def get_leaderboard(cls):
        """
        Kullanıcı skorlarını hesaplar ve sıralanmış bir kullanıcı listesi döndürür.
        Skor = (kullanıcının fikirlerindeki toplam destek) + (toplam değerlendirme * 2)
        """
        # Her gönderi için destek sayısını hesaplayan alt sorgu
        likes_sub = db.session.query(
            likes.c.post_id, func.count(likes.c.user_id).label('likes_count')
        ).group_by(likes.c.post_id).subquery()

        # Her gönderi için yorum sayısını hesaplayan alt sorgu
        comments_sub = db.session.query(
            Comment.post_id, func.count(Comment.id).label('comments_count')
        ).group_by(Comment.post_id).subquery()

        score_expression = func.sum(
            func.coalesce(likes_sub.c.likes_count, 0) +
            func.coalesce(comments_sub.c.comments_count, 0) * 2
        )

        # Ana sorgu
        leaderboard_query = db.session.query(
            User,
            score_expression.label('total_score'),
            func.count(Post.id).label('total_posts')
        ).join(
            Post, User.id == Post.author_id
        ).outerjoin(
            likes_sub, Post.id == likes_sub.c.post_id
        ).outerjoin(
            comments_sub, Post.id == comments_sub.c.post_id
        ).filter(Post.status == 'published').group_by(User.id).order_by(
            score_expression.desc(), func.count(Post.id).desc()
        )

        results = leaderboard_query.all()
        for user, score, posts_count in results:
            user.total_score = score if score is not None else 0
            user.total_posts = posts_count
        return [user for user, _, _ in results]

    def follow(self, user):
        if not self.is_following(user):
            self.followed.append(user)

    def unfollow(self, user):
        if self.is_following(user):
            self.followed.remove(user)

    def is_following(self, user):
        return self.followed.filter(
            followers.c.followed_id == user.id).count() > 0

    def followed_posts(self):
        return Post.query.join(
            followers, (followers.c.followed_id == Post.author_id)
        ).filter(
            followers.c.follower_id == self.id
        ).order_by(Post.created_at.desc())

class Post(db.Model):
    __tablename__ = "posts"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(250), nullable=False)
    slug = db.Column(db.String(255), unique=True, nullable=False)
    body = db.Column(db.Text, nullable=False)  # markdown saklanır
    summary = db.Column(db.String(600))        # AI tarafından oluşturulan özet
    seo_title = db.Column(db.String(255))
    read_time = db.Column(db.Integer)
    status = db.Column(db.String(20), default="draft")  # draft / published
    project_status = db.Column(db.String(20), default="idea") # idea / in_progress / completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    author = db.relationship("User", back_populates="posts")
    comments = db.relationship("Comment", backref="post", lazy="dynamic", cascade="all, delete-orphan")
    tags = db.relationship('Tag', secondary=post_tags, backref=db.backref('posts', lazy='dynamic'))

    def estimate_read_time(self):
        # Basit okum süresi tahmini: 200 kelime/dk
        words = len(self.body.split())
        self.read_time = max(1, words // 200)

    def __repr__(self):
        return f"<Post {self.title}>"

    @classmethod
    def get_trending(cls, days=7):
        """
        Son `days` gündeki fikirler için trend skorunu hesaplar ve sıralanmış bir liste döndürür.
        Skor = (destek sayısı) + (değerlendirme sayısı * 2)
        """
        from datetime import timedelta

        since_date = datetime.utcnow() - timedelta(days=days)

        likes_count_sub = db.session.query(
            likes.c.post_id, func.count(likes.c.user_id).label('num_likes')
        ).group_by(likes.c.post_id).subquery()

        comments_count_sub = db.session.query(
            Comment.post_id, func.count(Comment.id).label('num_comments')
        ).group_by(Comment.post_id).subquery()

        score_expression = (
            func.coalesce(likes_count_sub.c.num_likes, 0) +
            func.coalesce(comments_count_sub.c.num_comments, 0) * 2
        ).label('trending_score')

        trending_query = db.session.query(
            Post,
            score_expression
        ).outerjoin(
            likes_count_sub, Post.id == likes_count_sub.c.post_id
        ).outerjoin(
            comments_count_sub, Post.id == comments_count_sub.c.post_id
        ).filter(
            Post.status == 'published', Post.created_at >= since_date
        ).order_by(score_expression.desc())

        for post, score in trending_query.all():
            post.trending_score = score if score is not None else 0
        return [post for post, _ in trending_query.all()]
