"""REST API — JWT korumalı uç noktalar."""
from __future__ import annotations

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required

from ...repositories import get_post_repository, get_user_repository
from ...services import get_auth_service

api_bp = Blueprint("api", __name__)


@api_bp.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    user = get_auth_service().authenticate(data.get("email"), data.get("password"))
    if user:
        token = create_access_token(identity=str(user.id))
        return jsonify({
            "access_token": token,
            "user": {"id": user.id, "name": user.name},
        }), 200
    return jsonify({"error": "Geçersiz e-posta veya şifre"}), 401


@api_bp.route("/posts", methods=["GET"])
def get_posts():
    page = request.args.get("page", 1, type=int)
    pagination = get_post_repository().paginate_published(page=page, per_page=10)
    posts_data = [
        {
            "id": p.id,
            "title": p.title,
            "slug": p.slug,
            "summary": p.summary,
            "read_time": p.read_time,
            "author": p.author.name,
            "created_at": p.created_at.isoformat(),
        }
        for p in pagination.items
    ]
    return jsonify({
        "posts": posts_data,
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": pagination.page,
    }), 200


@api_bp.route("/users/<int:user_id>/posts", methods=["GET"])
def get_user_posts(user_id):
    user = get_user_repository().get_by_id(user_id)
    if not user:
        return jsonify({"error": "Kullanıcı bulunamadı"}), 404
    page = request.args.get("page", 1, type=int)
    pagination = get_post_repository().paginate_by_author(user_id, page=page, per_page=10)
    posts_data = [
        {
            "id": p.id,
            "title": p.title,
            "slug": p.slug,
            "summary": p.summary,
            "read_time": p.read_time,
            "created_at": p.created_at.isoformat(),
        }
        for p in pagination.items
    ]
    return jsonify({
        "author": user.name,
        "posts": posts_data,
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": pagination.page,
    }), 200


@api_bp.route("/protected", methods=["GET"])
@jwt_required()
def protected_route():
    return jsonify({"message": f"Başarılı! Kullanıcı ID: {get_jwt_identity()}"}), 200
