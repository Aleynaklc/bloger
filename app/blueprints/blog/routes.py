"""Blog HTTP katmanı."""
from __future__ import annotations

import os
from datetime import datetime

from flask import (
    Blueprint,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_babel import _
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from ...repositories import get_post_repository, get_tag_repository, get_user_repository
from ...models import Post
from ...services import get_ai_service, get_post_service, get_social_service
from ...utils.markdown import render_markdown_to_html
from .forms import CommentForm, PostForm

blog_bp = Blueprint("blog", __name__)


def _per_page() -> int:
    return current_app.config.get("POSTS_PER_PAGE", 10)


def _safe_referrer(fallback: str) -> str:
    ref = request.referrer
    if ref and ref.startswith(request.host_url):
        return ref
    return fallback


@blog_bp.route("/")
def index():
    page = request.args.get("page", 1, type=int)
    q = request.args.get("q", "")
    posts = get_post_repository().paginate_published(page=page, per_page=_per_page(), query=q)
    return render_template("posts_list.html", posts=posts)


@blog_bp.route("/create", methods=["GET", "POST"])
@login_required
def create_post():
    form = PostForm()
    if form.validate_on_submit():
        svc = get_post_service()
        post = svc.create(
            current_user,
            form.title.data,
            form.body.data,
            form.status.data,
            form.project_status.data,
            form.tags_string.data,
        )
        app = current_app._get_current_object()
        post_url = url_for("blog.post_detail", slug=post.slug, _external=True)
        svc.schedule_post_emails(app, post, current_user.email, post_url)
        flash(_("Fikriniz başarıyla paylaşıldı."), "success")
        return redirect(url_for("blog.post_detail", slug=post.slug))
    return render_template("create_post.html", form=form)


@blog_bp.route("/post/<slug>", methods=["GET", "POST"])
def post_detail(slug):
    post = get_post_repository().get_published_by_slug(slug)
    if not post:
        from flask import abort
        abort(404)
    html = render_markdown_to_html(post.body)
    form = CommentForm()
    if form.validate_on_submit():
        if not current_user.is_authenticated:
            flash(_("Değerlendirme yapmak için giriş yapmalısınız."), "warning")
            return redirect(url_for("auth.login", next=url_for("blog.post_detail", slug=slug)))
        get_post_service().add_comment(post, current_user, form.body.data)
        flash(_("Değerlendirmeniz başarıyla eklendi."), "success")
        return redirect(url_for("blog.post_detail", slug=slug) + "#comments")
    return render_template("post_detail.html", post=post, html=html, form=form)


@blog_bp.route("/edit/<int:post_id>", methods=["GET", "POST"])
@login_required
def edit_post(post_id):
    post = get_post_repository().get_by_id(post_id)
    if not post:
        from flask import abort
        abort(404)
    if not get_post_service().user_can_edit(post, current_user):
        flash(_("Bu fikri düzenleme yetkiniz yok."), "danger")
        return redirect(url_for("blog.index"))
    form = PostForm(obj=post)
    if request.method == "GET":
        form.tags_string.data = ", ".join(t.name for t in post.tags)
    if form.validate_on_submit():
        get_post_service().update(
            post,
            form.title.data,
            form.body.data,
            form.status.data,
            form.project_status.data,
            form.tags_string.data,
        )
        flash(_("Fikriniz güncellendi."), "success")
        return redirect(url_for("blog.post_detail", slug=post.slug))
    return render_template("edit_post.html", form=form, post=post)


@blog_bp.route("/my_posts")
@login_required
def my_posts():
    page = request.args.get("page", 1, type=int)
    posts = current_user.posts.order_by(Post.created_at.desc()).paginate(
        page=page, per_page=_per_page(), error_out=False
    )
    return render_template("my_posts.html", posts=posts)


@blog_bp.route("/delete/<int:post_id>", methods=["POST"])
@login_required
def delete_post(post_id):
    post = get_post_repository().get_by_id(post_id)
    if not post or not get_post_service().user_can_edit(post, current_user):
        flash(_("İzin verilmedi."), "danger")
        return redirect(url_for("blog.index"))
    get_post_service().delete(post)
    flash(_("Fikir başarıyla silindi."), "info")
    return redirect(url_for("auth.dashboard"))


@blog_bp.route("/like/<int:post_id>", methods=["POST"])
@login_required
def like_post(post_id):
    post = get_post_repository().get_by_id(post_id)
    if not post:
        from flask import abort
        abort(404)
    liked = get_post_service().toggle_like(post, current_user)
    flash(
        _("Fikri desteklediniz!") if liked else _("Fikri desteklemekten vazgeçtiniz."),
        "success" if liked else "info",
    )
    return redirect(_safe_referrer(url_for("blog.post_detail", slug=post.slug)))


@blog_bp.route("/bookmark/<int:post_id>", methods=["POST"])
@login_required
def bookmark_post(post_id):
    post = get_post_repository().get_by_id(post_id)
    if not post:
        from flask import abort
        abort(404)
    bookmarked = get_post_service().toggle_bookmark(post, current_user)
    flash(
        _("Fikri daha sonra incelemek için kaydettiniz.") if bookmarked
        else _("Fikri kaydedilenlerden çıkardınız."),
        "success" if bookmarked else "info",
    )
    return redirect(_safe_referrer(url_for("blog.post_detail", slug=post.slug)))


@blog_bp.route("/bookmarks")
@login_required
def my_bookmarks():
    page = request.args.get("page", 1, type=int)
    posts = current_user.bookmarked_posts.paginate(
        page=page, per_page=_per_page(), error_out=False
    )
    return render_template("bookmarks.html", posts=posts)


@blog_bp.route("/author/<int:user_id>")
def author_profile(user_id):
    user = get_user_repository().get_by_id(user_id)
    if not user:
        from flask import abort
        abort(404)
    page = request.args.get("page", 1, type=int)
    posts = get_post_repository().paginate_by_author(user_id, page=page, per_page=_per_page())
    return render_template("posts_list.html", posts=posts, author=user)


@blog_bp.route("/tag/<slug>")
def tag_posts(slug):
    tag = get_tag_repository().get_by_slug(slug)
    if not tag:
        from flask import abort
        abort(404)
    page = request.args.get("page", 1, type=int)
    posts = get_post_repository().paginate_by_tag(tag, page=page, per_page=_per_page())
    return render_template("posts_list.html", posts=posts, tag=tag)


@blog_bp.route("/trending")
def trending():
    posts = get_post_repository().get_trending(days=7)
    return render_template("trending_posts.html", posts=posts, title="Trend Olan Fikirler")


@blog_bp.route("/leaderboard")
def leaderboard():
    users = get_user_repository().get_leaderboard()
    return render_template("leaderboard.html", users=users, title="Liderlik Tablosu")


@blog_bp.route("/follow/<int:user_id>", methods=["POST"])
@login_required
def follow(user_id):
    user = get_user_repository().get_by_id(user_id)
    if not user:
        from flask import abort
        abort(404)
    if user == current_user:
        flash(_("Kendinizi takip edemezsiniz."), "warning")
        return redirect(url_for("blog.author_profile", user_id=user_id))
    get_social_service().follow(current_user, user)
    flash(_("%(username)s adlı kullanıcıyı takip etmeye başladınız.", username=user.name), "success")
    return redirect(_safe_referrer(url_for("blog.author_profile", user_id=user_id)))


@blog_bp.route("/unfollow/<int:user_id>", methods=["POST"])
@login_required
def unfollow(user_id):
    user = get_user_repository().get_by_id(user_id)
    if not user:
        from flask import abort
        abort(404)
    if user == current_user:
        flash(_("Kendinizi takipten çıkamazsınız."), "warning")
        return redirect(url_for("blog.author_profile", user_id=user_id))
    get_social_service().unfollow(current_user, user)
    flash(_("%(username)s adlı kullanıcıyı takipten çıktınız.", username=user.name), "info")
    return redirect(_safe_referrer(url_for("blog.author_profile", user_id=user_id)))


@blog_bp.route("/feed")
@login_required
def feed():
    page = request.args.get("page", 1, type=int)
    posts = current_user.followed_posts().paginate(
        page=page, per_page=_per_page(), error_out=False
    )
    return render_template("feed.html", posts=posts, title="Takip Ettiklerimden Fikirler")


@blog_bp.route("/language/<language>")
def set_language(language=None):
    session["language"] = language
    return redirect(_safe_referrer(url_for("blog.index")))


@blog_bp.route("/translate_post/<int:post_id>", methods=["POST"])
def translate_post_api(post_id):
    post = get_post_repository().get_by_id(post_id)
    if not post:
        from flask import abort
        abort(404)
    lang_code = session.get(
        "language",
        request.accept_languages.best_match(current_app.config.get("LANGUAGES", ["tr"])),
    )
    target_lang = {"tr": "Turkish", "en": "English"}.get(lang_code, "Turkish")
    translated = get_ai_service().translate_content(
        post.title, post.summary or "", post.body, target_lang
    )
    return jsonify({
        "title": translated["title"],
        "summary": translated["summary"],
        "html": render_markdown_to_html(translated["body"]),
    })


@blog_bp.route("/upload_image", methods=["POST"])
@login_required
def upload_image():
    if "image" not in request.files:
        return jsonify({"error": "Dosya bulunamadı"}), 400
    file = request.files["image"]
    if not file.filename:
        return jsonify({"error": "Dosya seçilmedi"}), 400
    if file.content_type not in ("image/png", "image/jpeg", "image/gif", "image/webp"):
        return jsonify({"error": "Geçersiz dosya formatı"}), 400
    ext = file.filename.rsplit(".", 1)[-1].lower()
    if ext not in current_app.config["ALLOWED_EXTENSIONS"]:
        return jsonify({"error": "İzin verilmeyen dosya türü"}), 400
    filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{secure_filename(file.filename)}"
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_folder, exist_ok=True)
    file.save(os.path.join(upload_folder, filename))
    return jsonify({"url": url_for("static", filename=f"uploads/{filename}")})
