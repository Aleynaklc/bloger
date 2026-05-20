# app/auth/routes.py
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from ..models import User, Post, Notification
from ..extensions import db, login_manager
from flask_babel import _
from .forms import LoginForm, RegisterForm, ProfileForm, ResetPasswordRequestForm, ResetPasswordForm
from ..utils.mail_utils import send_email

auth_bp = Blueprint("auth", __name__, template_folder="templates", url_prefix="/auth")

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash(_("Bu e-posta adresi zaten kayıtlı."), "danger")
            return redirect(url_for("auth.register"))

        user = User(
            name=form.name.data,
            email=form.email.data
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash(_("Hesabınız başarıyla oluşturuldu. Lütfen giriş yapın."), "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html", form=form)

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            flash(_("Giriş başarılı."), "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("auth.dashboard"))
        else:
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
    page = request.args.get('page', 1, type=int)
    posts = current_user.posts.order_by(Post.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template("dashboard.html", posts=posts)

@auth_bp.route('/notifications')
@login_required
def notifications():
    notifications = current_user.notifications.order_by(Notification.timestamp.desc()).all()
    # Sayfa açıldığında okunmamışları 'okundu' olarak işaretle
    unread_notifications = current_user.notifications.filter_by(is_read=False)
    for n in unread_notifications:
        n.is_read = True
    db.session.commit()
    return render_template('notifications.html', notifications=notifications, title="Bildirimler")

@auth_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.bio = form.bio.data
        current_user.twitter_url = form.twitter_url.data
        current_user.instagram_url = form.instagram_url.data
        current_user.youtube_url = form.youtube_url.data
        current_user.linkedin_url = form.linkedin_url.data
        db.session.commit()
        flash(_("Profiliniz başarıyla güncellendi."), "success")
        return redirect(url_for('blog.author_profile', user_id=current_user.id))
    return render_template("edit_profile.html", form=form, title="Profili Düzenle")

@auth_bp.route('/reset_password_request', methods=['GET', 'POST'])
def reset_password_request():
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard'))
    form = ResetPasswordRequestForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user:
            token = user.get_reset_password_token()
            reset_url = url_for('auth.reset_password', token=token, _external=True)
            send_email(
                subject=_("SmartWrites - Şifre Sıfırlama Talebi"),
                recipients=[user.email],
                template_name="reset_password",
                html_template="reset_password",
                context={"user": user, "reset_url": reset_url}
            )
        flash(_('Şifre sıfırlama talimatları e-posta adresinize gönderildi.'), 'info')
        return redirect(url_for('auth.login'))
    return render_template('reset_password_request.html', title=_('Şifremi Unuttum'), form=form)

@auth_bp.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard'))
    user = User.verify_reset_password_token(token)
    if not user:
        flash(_('Geçersiz veya süresi dolmuş bir bağlantı.'), 'danger')
        return redirect(url_for('auth.reset_password_request'))
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash(_('Şifreniz başarıyla güncellendi. Lütfen giriş yapın.'), 'success')
        return redirect(url_for('auth.login'))
    return render_template('reset_password.html', title=_('Şifreyi Sıfırla'), form=form)
