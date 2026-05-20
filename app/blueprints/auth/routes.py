"""Auth HTTP katmanı — ince controller."""
from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_babel import _
from flask_login import current_user, login_required, login_user, logout_user

from ...models import Post
from ...repositories import get_user_repository
from ...services import get_auth_service, get_email_service, get_notification_service
from .forms import (
    LoginForm,
    ProfileForm,
    RegisterForm,
    ResetPasswordForm,
    ResetPasswordRequestForm,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        user, error = get_auth_service().register(
            form.name.data, form.email.data, form.password.data
        )
        if error == "email_exists":
            flash(_("Bu e-posta adresi zaten kayıtlı."), "danger")
            return redirect(url_for("auth.register"))
        flash(_("Hesabınız başarıyla oluşturuldu. Lütfen giriş yapın."), "success")
        return redirect(url_for("auth.login"))
    return render_template("register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = get_auth_service().authenticate(form.email.data, form.password.data)
        if user:
            login_user(user)
            flash(_("Giriş başarılı."), "success")
            return redirect(request.args.get("next") or url_for("auth.dashboard"))
        flash(_("Geçersiz e-posta veya şifre."), "danger")
    return render_template("login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash(_("Başarıyla çıkış yaptınız."), "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/dashboard")
@login_required
def dashboard():
    from flask import current_app

    page = request.args.get("page", 1, type=int)
    per_page = current_app.config.get("POSTS_PER_PAGE", 10)
    posts = current_user.posts.order_by(Post.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return render_template("dashboard.html", posts=posts)


@auth_bp.route("/notifications")
@login_required
def notifications():
    svc = get_notification_service()
    items = svc.list_for_user(current_user)
    svc.mark_all_read(current_user)
    return render_template("notifications.html", notifications=items, title="Bildirimler")


@auth_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        get_auth_service().update_profile(
            current_user,
            {
                "bio": form.bio.data,
                "twitter_url": form.twitter_url.data,
                "instagram_url": form.instagram_url.data,
                "youtube_url": form.youtube_url.data,
                "linkedin_url": form.linkedin_url.data,
            },
        )
        flash(_("Profiliniz başarıyla güncellendi."), "success")
        return redirect(url_for("blog.author_profile", user_id=current_user.id))
    return render_template("edit_profile.html", form=form, title="Profili Düzenle")


@auth_bp.route("/reset_password_request", methods=["GET", "POST"])
def reset_password_request():
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))
    form = ResetPasswordRequestForm()
    if form.validate_on_submit():
        user = get_user_repository().get_by_email(form.email.data)
        if user:
            token = user.get_reset_password_token()
            reset_url = url_for("auth.reset_password", token=token, _external=True)
            get_email_service().send(
                subject=_("SmartWrites - Şifre Sıfırlama Talebi"),
                recipients=[user.email],
                template_name="reset_password",
                html_template="reset_password",
                context={"user": user, "reset_url": reset_url},
            )
        flash(_("Şifre sıfırlama talimatları e-posta adresinize gönderildi."), "info")
        return redirect(url_for("auth.login"))
    return render_template("reset_password_request.html", title=_("Şifremi Unuttum"), form=form)


@auth_bp.route("/reset_password/<token>", methods=["GET", "POST"])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))
    user = get_auth_service().get_user_for_reset_token(token)
    if not user:
        flash(_("Geçersiz veya süresi dolmuş bir bağlantı."), "danger")
        return redirect(url_for("auth.reset_password_request"))
    form = ResetPasswordForm()
    if form.validate_on_submit():
        get_auth_service().reset_password(user, form.password.data)
        flash(_("Şifreniz başarıyla güncellendi. Lütfen giriş yapın."), "success")
        return redirect(url_for("auth.login"))
    return render_template("reset_password.html", title=_("Şifreyi Sıfırla"), form=form)
