# app/auth/forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, URL
from flask_babel import lazy_gettext as _l

class LoginForm(FlaskForm):
    email = StringField(_l("E-posta"), validators=[DataRequired(), Email()])
    password = PasswordField(_l("Şifre"), validators=[DataRequired()])
    submit = SubmitField(_l("Giriş Yap"))

class RegisterForm(FlaskForm):
    name = StringField(_l("İsim"), validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField(_l("E-posta"), validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField(_l("Şifre"), validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField(_l("Şifreyi Onayla"), validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField(_l("Kayıt Ol"))

class ProfileForm(FlaskForm):
    bio = TextAreaField(_l("Hakkımda"), validators=[Optional(), Length(max=250)])
    twitter_url = StringField(_l("Twitter (X) URL"), validators=[Optional(), URL()])
    instagram_url = StringField(_l("Instagram URL"), validators=[Optional(), URL()])
    youtube_url = StringField(_l("YouTube URL"), validators=[Optional(), URL()])
    linkedin_url = StringField(_l("LinkedIn URL"), validators=[Optional(), URL()])
    submit = SubmitField(_l("Profili Güncelle"))

class ResetPasswordRequestForm(FlaskForm):
    email = StringField(_l('E-posta'), validators=[DataRequired(), Email()])
    submit = SubmitField(_l('Şifre Sıfırlama Bağlantısı Gönder'))

class ResetPasswordForm(FlaskForm):
    password = PasswordField(_l('Yeni Şifre'), validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField(_l('Yeni Şifreyi Onayla'), validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField(_l('Şifreyi Sıfırla'))