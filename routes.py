# app/api/routes.py
from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from ..models import Post, User
from ..extensions import db

api_bp = Blueprint("api", __name__)

@api_bp.route("/auth/login", methods=["POST"])
def login():
    """Kullanıcı girişi yapar ve JWT Token döner."""
    data = request.get_json() or {}
    email = data.get("email")
    password = data.get("password")

    user = User.query.filter_by(email=email).first()
    if user and user.check_password(password):
        # Token oluşturulurken identity olarak kullanıcının ID'si verilir
        access_token = create_access_token(identity=str(user.id))
        return jsonify({"access_token": access_token, "user": {"id": user.id, "name": user.name}}), 200
    
    return jsonify({"error": "Geçersiz e-posta veya şifre"}), 401

@api_bp.route("/posts", methods=["GET"])
def get_posts():
    """Yayınlanmış yazıları sayfalayarak (pagination) JSON olarak döner."""
    page = request.args.get('page', 1, type=int)
    pagination = Post.query.filter_by(status="published").order_by(Post.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    
    posts_data = [{
        "id": p.id,
        "title": p.title,
        "slug": p.slug,
        "summary": p.summary,
        "read_time": p.read_time,
        "author": p.author.name,
        "created_at": p.created_at.isoformat()
    } for p in pagination.items]

    return jsonify({
        "posts": posts_data,
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": pagination.page
    }), 200

@api_bp.route("/users/<int:user_id>/posts", methods=["GET"])
def get_user_posts(user_id):
    """Belirli bir kullanıcının yayınlanmış yazılarını döner."""
    user = User.query.get_or_404(user_id)
    page = request.args.get('page', 1, type=int)
    pagination = user.posts.filter_by(status="published").order_by(Post.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    
    posts_data = [{
        "id": p.id,
        "title": p.title,
        "slug": p.slug,
        "summary": p.summary,
        "read_time": p.read_time,
        "created_at": p.created_at.isoformat()
    } for p in pagination.items]

    return jsonify({
        "author": user.name,
        "posts": posts_data,
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": pagination.page
    }), 200

@api_bp.route("/protected", methods=["GET"])
@jwt_required()
def protected_route():
    """JWT Token'ın çalışıp çalışmadığını test etmek için gizli uç nokta."""
    current_user_id = get_jwt_identity()
    return jsonify({"message": f"Başarılı! Girdiğiniz kullanıcının ID'si: {current_user_id}"}), 200