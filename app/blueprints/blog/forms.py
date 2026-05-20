from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional
from flask_babel import lazy_gettext as _l


class PostForm(FlaskForm):
    title = StringField(_l("Başlık"), validators=[DataRequired(), Length(min=3, max=250)])
    body = TextAreaField(_l("İçerik (Markdown)"), validators=[DataRequired(), Length(min=10)])
    tags_string = StringField(_l("Etiketler (Virgülle ayırın)"), validators=[Optional(), Length(max=200)])
    status = SelectField(
        _l("Görünürlük"),
        choices=[
            ("draft", _l("Taslak (Sadece ben görebilirim)")),
            ("published", _l("Yayınla (Herkes görebilir)")),
        ],
    )
    project_status = SelectField(
        _l("Proje Durumu"),
        choices=[
            ("idea", "💡 Fikir"),
            ("in_progress", "🛠️ Geliştiriliyor"),
            ("completed", "✅ Tamamlandı"),
        ],
    )
    submit = SubmitField(_l("Kaydet"))


class CommentForm(FlaskForm):
    body = TextAreaField(_l("Yorumunuz"), validators=[DataRequired(), Length(min=1, max=500)])
    submit = SubmitField(_l("Gönder"))
