from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from sqlalchemy import select
from werkzeug.security import check_password_hash, generate_password_hash
from wtforms import EmailField, PasswordField, BooleanField, SubmitField, StringField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError

from . import db, model

bp = Blueprint('auth', __name__)


def normalize_email(email: str) -> str:
    return email.strip().lower()

def safe_next_page(default_endpoint = 'main.index'):
    next_page = request.args.get('next')
    if not next_page or not next_page.startswith('/') or next_page.startswith('//'):
        next_page = url_for(default_endpoint)
    return next_page

class LoginForm(FlaskForm):
    email = EmailField('Email', validators = [DataRequired(), Email(), Length(max = 128)])
    password = PasswordField('Password', validators = [DataRequired(), Length(min = 8, max = 128)])
    remember = BooleanField('Remember me')
    submit = SubmitField('Log in')

class RegisterForm(FlaskForm):
    name = StringField('Name', validators = [DataRequired(), Length(max = 64)])
    email = EmailField('Email', validators = [DataRequired(), Email(), Length(max = 128)])
    password = PasswordField('Password', validators = [DataRequired(), Length(min = 8, max = 128)])
    confirm = PasswordField('Confirm Password', validators = [DataRequired(),
                                                    EqualTo('password', message = 'Passwords must match')])
    submit = SubmitField('Create account')

    def validate_name(self, field):
        field.data = field.data.strip()
        if not field.data:
            raise ValidationError('This field is required')

    def validate_email(self, field):
        email = normalize_email(field.data)
        if db.session.scalar(select(model.User).where(model.User.email == email)):
            raise ValidationError('This email is already registed')


@bp.route('/register', methods = ['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    form = RegisterForm()
    if form.validate_on_submit():
        user = model.User(
            name = form.name.data.strip(),
            email = normalize_email(form.email.data),
            password = generate_password_hash(form.password.data),
            role = model.UserRole.CUSTOMER
        )
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash('Account successfully created')
        return redirect(safe_next_page())
    
    return render_template('register.html', form = form)

@bp.route('/login', methods = ['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.scalar(select(model.User).where(model.User.email == form.email.data))
        if user is None or not check_password_hash(user.password, form.password.data):
            flash('Invalid email or password', 'error')
        else:
            login_user(user, remember = form.remember.data)
            next_page = request.args.get('next')
            if not next_page or not next_page.startswith('/') or next_page.startswith('//'):
                next_page = url_for('main.index')
            return redirect(next_page)
    return render_template('login.html', form = form)


@bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.index'))
