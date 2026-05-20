
# app/blog/routes.py
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, jsonify
from flask_login import login_required, current_user
from ..extensions import db
from ..models import Post, User, Comment, Tag
from .forms import PostForm, CommentForm
from .utils import render_markdown_to_html, generate_unique_slug, estimate_read_time, generate_summary_and_seo 
from flask_babel import _
from ..utils.mail_utils import send_email
from threading import Thread
from slugify import slugify
from werkzeug.utils import secure_filename
import os

blog_bp = Blueprint("blog", __name__, template_folder="templates")

def process_tags(tags_string):
    if not tags_string:
        return []
    tag_names = [t.strip() for t in tags_string.split(',') if t.strip()]
    tags = []
    for name in tag_names:
        slug = slugify(name)[:50]
        tag = Tag.query.filter_by(slug=slug).first()
        if not tag:
            tag = Tag(name=name, slug=slug)
            db.session.add(tag)
        tags.append(tag)
    return tags

def send_post_notifications_async(app, post_id, current_user_email, post_url):
    """
    E-posta gönderimlerini ana akıştan bağımsız (arka planda) yapmak için fonksiyon.
    """
    with app.app_context():
        post = Post.query.get(post_id)
        if not post:
            return
            
        # 1) Yazarın kaydı hakkında bilgilendir
        try:
            context = {"author": post.author, "post": post, "post_url": post_url}
            send_email(
                subject=_("Fikriniz sisteme kaydedildi: %(title)s", title=post.title),
                recipients=[post.author.email],
                template_name="new_post_author",
                html_template="new_post_author",
                context=context
            )
        except Exception as e:
            app.logger.error(f"Email send error (author): {e}")

        # 2) Eğer yayınlandıysa tüm abonelere bildir
        if post.status == "published":
            recipients = [u.email for u in User.query.filter(User.email != None).all() if u.email != current_user_email]
            for recipient in recipients:
                try:
                    context = {"user": {"email": recipient}, "post": post, "post_url": post_url}
                    send_email(
                        subject=_("Ağda yeni bir fikir paylaşıldı: %(title)s", title=post.title), recipients=[recipient],
                        template_name="new_post_subscriber", html_template="new_post_subscriber", context=context)
                except Exception as e:
                    app.logger.warning(f"Email send error (subscriber {recipient}): {e}")

@blog_bp.route("/")
def index():
    page = request.args.get('page', 1, type=int)
    q = request.args.get('q', '')
    query = Post.query.filter_by(status="published")
    if q:
        query = query.filter(Post.title.ilike(f"%{q}%") | Post.body.ilike(f"%{q}%"))
    posts = query.order_by(Post.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template("posts_list.html", posts=posts)

@blog_bp.route("/create", methods=["GET", "POST"])
@login_required
def create_post():
    form = PostForm()
    if form.validate_on_submit():
        post = Post(
            title=form.title.data,
            body=form.body.data,
            status=form.status.data,
            project_status=form.project_status.data,
            author=current_user
        )
        # slug ve read_time
        post.slug = generate_unique_slug(post.title)
        post.estimate_read_time()

        # OpenAI -> summary & seo (synchronous call; küçük içerikler için OK)
        ai = generate_summary_and_seo(post.body)
        post.summary = ai.get("summary") or ""
        if ai.get("seo_titles"):
            # ilk öneriyi seo_title olarak al
            post.seo_title = ai["seo_titles"][0]

        post.tags = process_tags(form.tags_string.data)
        db.session.add(post)
        db.session.commit()

        # --- E-POSTA GÖNDERİMLERİ (ASENKRON / THREADING) ---
        app = current_app._get_current_object()
        post_url = url_for("blog.post_detail", slug=post.slug, _external=True)
        Thread(target=send_post_notifications_async, args=(app, post.id, current_user.email, post_url)).start()

        flash(_("Fikriniz başarıyla paylaşıldı."), "success")
        return redirect(url_for("blog.post_detail", slug=post.slug))
    return render_template("create_post.html", form=form)

@blog_bp.route("/<slug>", methods=["GET", "POST"])
def post_detail(slug):
    post = Post.query.filter_by(slug=slug, status="published").first_or_404()
    html = render_markdown_to_html(post.body)
    
    form = CommentForm()
    if form.validate_on_submit():
        if not current_user.is_authenticated:
            flash(_("Değerlendirme yapmak için giriş yapmalısınız."), "warning")
            return redirect(url_for('auth.login', next=url_for('blog.post_detail', slug=slug)))

        comment = Comment(body=form.body.data, author=current_user, post=post)
        db.session.add(comment)
        db.session.commit()
        if post.author != current_user:
            post.author.add_notification('new_comment', {
                'post_slug': post.slug,
                'post_title': post.title,
                'actor_name': current_user.name
            })
            db.session.commit()
        flash(_("Değerlendirmeniz başarıyla eklendi."), "success")
        return redirect(url_for('blog.post_detail', slug=slug) + '#comments')

    return render_template("post_detail.html", post=post, html=html, form=form)

@blog_bp.route("/edit/<int:post_id>", methods=["GET", "POST"])
@login_required
def edit_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post.author != current_user:
        flash(_("Bu fikri düzenleme yetkiniz yok."), "danger")
        return redirect(url_for("blog.index"))
    form = PostForm(obj=post)
    if request.method == "GET":
        form.tags_string.data = ", ".join([t.name for t in post.tags])
    if form.validate_on_submit():
        post.title = form.title.data
        post.body = form.body.data
        post.status = form.status.data
        post.project_status = form.project_status.data
        # Eğer başlık değiştiyse slug yeniden oluştur (opsiyonel)
        if not post.slug or post.title != form.title.data:
            post.slug = generate_unique_slug(post.title)
        post.estimate_read_time()

        # Yeniden AI özet/seo güncelle
        ai = generate_summary_and_seo(post.body)
        post.summary = ai.get("summary") or post.summary
        if ai.get("seo_titles"):
            post.seo_title = ai["seo_titles"][0]

        post.tags = process_tags(form.tags_string.data)
        db.session.commit()
        flash(_("Fikriniz güncellendi."), "success")
        return redirect(url_for("blog.post_detail", slug=post.slug))
    return render_template("edit_post.html", form=form, post=post)

@blog_bp.route("/my_posts")
@login_required
def my_posts():
    page = request.args.get('page', 1, type=int)
    posts = current_user.posts.order_by(Post.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template("my_posts.html", posts=posts)

@blog_bp.route("/delete/<int:post_id>", methods=["POST"])
@login_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post.author != current_user:
        flash(_("İzin verilmedi."), "danger")
        return redirect(url_for("blog.index"))
    db.session.delete(post)
    db.session.commit()
    flash(_("Fikir başarıyla silindi."), "info")
    return redirect(url_for("auth.dashboard"))

@blog_bp.route("/like/<int:post_id>", methods=["POST"])
@login_required
def like_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post in current_user.liked_posts:
        current_user.liked_posts.remove(post)
        flash(_("Fikri desteklemekten vazgeçtiniz."), "info")
    else:
        current_user.liked_posts.append(post)
        flash(_("Fikri desteklediniz!"), "success")
        if post.author != current_user:
            post.author.add_notification('new_like', {
                'post_slug': post.slug,
                'post_title': post.title,
                'actor_name': current_user.name
            })
    db.session.commit()
    return redirect(request.referrer or url_for('blog.post_detail', slug=post.slug))

@blog_bp.route("/bookmark/<int:post_id>", methods=["POST"])
@login_required
def bookmark_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post in current_user.bookmarked_posts:
        current_user.bookmarked_posts.remove(post)
        flash(_("Fikri kaydedilenlerden çıkardınız."), "info")
    else:
        current_user.bookmarked_posts.append(post)
        flash(_("Fikri daha sonra incelemek için kaydettiniz."), "success")
    db.session.commit()
    return redirect(request.referrer or url_for('blog.post_detail', slug=post.slug))

@blog_bp.route("/bookmarks")
@login_required
def my_bookmarks():
    page = request.args.get('page', 1, type=int)
    posts = current_user.bookmarked_posts.paginate(page=page, per_page=10, error_out=False)
    return render_template("bookmarks.html", posts=posts)

@blog_bp.route("/author/<int:user_id>")
def author_profile(user_id):
    """Belirli bir yazarın yayınlanmış tüm yazılarını listeler."""
    user = User.query.get_or_404(user_id)
    page = request.args.get('page', 1, type=int)
    posts = user.posts.filter_by(status="published").order_by(Post.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template("posts_list.html", posts=posts, author=user)

@blog_bp.route("/tag/<slug>")
def tag_posts(slug):
    tag = Tag.query.filter_by(slug=slug).first_or_404()
    page = request.args.get('page', 1, type=int)
    posts = tag.posts.filter_by(status="published").order_by(Post.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template("posts_list.html", posts=posts, tag=tag)

@blog_bp.route("/trending")
def trending():
    """
    Son 7 günde en çok etkileşim alan fikirleri gösterir.
    """
    trending_posts = Post.get_trending(days=7)
    return render_template("trending_posts.html", posts=trending_posts, title="Trend Olan Fikirler")

@blog_bp.route("/leaderboard")
def leaderboard():
    """
    Kullanıcıları (Influencer'ları) platformda aldıkları toplam etkileşime göre sıralar.
    """
    leaderboard_users = User.get_leaderboard()
    return render_template("leaderboard.html", users=leaderboard_users, title="Liderlik Tablosu")

@blog_bp.route('/follow/<int:user_id>', methods=['POST'])
@login_required
def follow(user_id):
    user = User.query.get_or_404(user_id)
    if user == current_user:
        flash(_('Kendinizi takip edemezsiniz.'), 'warning')
        return redirect(url_for('blog.author_profile', user_id=user_id))
    current_user.follow(user)
    user.add_notification('new_follower', {
        'actor_name': current_user.name,
        'actor_id': current_user.id
    })
    db.session.commit()
    flash(_('%(username)s adlı kullanıcıyı takip etmeye başladınız.', username=user.name), 'success')
    return redirect(request.referrer or url_for('blog.author_profile', user_id=user_id))

@blog_bp.route('/unfollow/<int:user_id>', methods=['POST'])
@login_required
def unfollow(user_id):
    user = User.query.get_or_404(user_id)
    if user == current_user:
        flash(_('Kendinizi takipten çıkamazsınız.'), 'warning')
        return redirect(url_for('blog.author_profile', user_id=user_id))
    current_user.unfollow(user)
    db.session.commit()
    flash(_('%(username)s adlı kullanıcıyı takipten çıktınız.', username=user.name), 'info')
    return redirect(request.referrer or url_for('blog.author_profile', user_id=user_id))

@blog_bp.route('/feed')
@login_required
def feed():
    page = request.args.get('page', 1, type=int)
    posts = current_user.followed_posts().paginate(page=page, per_page=10, error_out=False)
    return render_template('feed.html', posts=posts, title="Takip Ettiklerimden Fikirler")

@blog_bp.route('/language/<language>')
def set_language(language=None):
    session['language'] = language
    return redirect(request.referrer)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

@blog_bp.route("/upload_image", methods=["POST"])
@login_required
def upload_image():
    if 'image' not in request.files:
        return jsonify({"error": "Dosya bulunamadı"}), 400
    file = request.files['image']
    if file.filename == '':
        return jsonify({"error": "Dosya seçilmedi"}), 400
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Dosya adını benzersiz yap
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        filename = f"{timestamp}_{filename}"
        
        upload_folder = current_app.config['UPLOAD_FOLDER']
        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder)
            
        file.save(os.path.join(upload_folder, filename))
        
        file_url = url_for('static', filename=f'uploads/{filename}', _external=False)
        return jsonify({"url": file_url})
    
    return jsonify({"error": "İzin verilmeyen dosya türü"}), 400
