from flask import Flask, render_template, jsonify, request, g, session, redirect, url_for, flash, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os
import random
import json
import uuid
import re
import sqlite3
from datetime import datetime, timedelta
from slugify import slugify as python_slugify

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'ecotrack.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'ecotrack-dev-secret-key-change-in-production'
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload

# Ensure upload folders exist
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'avatars'), exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'covers'), exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'blog'), exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'recipes'), exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'products'), exist_ok=True)

db = SQLAlchemy(app)

# ===================== MODELS =====================

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    public_id = db.Column(db.String(20), unique=True, nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    email_verified = db.Column(db.Boolean, default=False)
    verification_code = db.Column(db.String(6))
    verification_expires = db.Column(db.DateTime)
    phone = db.Column(db.String(20))
    avatar_url = db.Column(db.String(500))
    cover_url = db.Column(db.String(500))
    bio = db.Column(db.Text)
    is_dev = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    blog_posts = db.relationship('BlogPost', backref='author', lazy=True, cascade='all, delete-orphan')
    recipes = db.relationship('Recipe', backref='author', lazy=True, cascade='all, delete-orphan')
    comments = db.relationship('Comment', backref='author', lazy=True, cascade='all, delete-orphan')
    likes = db.relationship('Like', backref='author', lazy=True, cascade='all, delete-orphan')
    reviews = db.relationship('ProductReview', backref='author', lazy=True, cascade='all, delete-orphan')
    settings = db.relationship('UserSettings', backref='user', lazy=True, uselist=False, cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='user', lazy=True, cascade='all, delete-orphan', order_by='Notification.created_at.desc()')

    def get_avatar(self):
        return self.avatar_url or '/static/images/default-avatar.svg'

    def get_cover(self):
        return self.cover_url or '/static/images/default-cover.svg'

    def to_dict(self, public=False):
        data = {
            'id': self.id,
            'public_id': self.public_id,
            'username': self.username,
            'avatar': self.get_avatar(),
            'bio': self.bio or '',
            'created_at': self.created_at.strftime('%d.%m.%Y') if self.created_at else ''
        }
        if not public:
            data['email'] = self.email if self.settings and self.settings.show_email else None
            data['phone'] = self.phone if self.settings and self.settings.show_phone else None
        return data

class UserSettings(db.Model):
    __tablename__ = 'user_settings'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True)
    # Security settings
    two_factor_enabled = db.Column(db.Boolean, default=False)
    login_notifications = db.Column(db.Boolean, default=True)
    profile_visible = db.Column(db.Boolean, default=True)
    show_email = db.Column(db.Boolean, default=False)
    show_phone = db.Column(db.Boolean, default=False)
    # Notification settings
    email_news = db.Column(db.Boolean, default=True)
    email_comments = db.Column(db.Boolean, default=True)
    email_likes = db.Column(db.Boolean, default=True)

class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.String(500))
    icon = db.Column(db.String(50), default='leaf')
    products = db.relationship('Product', backref='category_obj', lazy=True)

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    barcode = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    brand = db.Column(db.String(100))
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'))
    image_url = db.Column(db.String(500))
    ingredients = db.Column(db.Text)
    packaging_type = db.Column(db.String(100))
    packaging_recyclable = db.Column(db.Boolean, default=False)
    origin = db.Column(db.String(100))
    description = db.Column(db.Text)
    eco_score = db.Column(db.Integer, nullable=True)  # dynamic cache
    eco_grade = db.Column(db.String(5), nullable=True)
    additives = db.Column(db.Text)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    
    reviews = db.relationship('ProductReview', backref='product', lazy=True)
    likes = db.relationship('Like', primaryjoin="and_(Like.target_type=='product', Like.target_id==foreign(Product.id))", lazy=True, viewonly=True)
    ingredient_links = db.relationship('RecipeIngredient', backref='product', lazy=True)

    def to_dict(self):
        stats = self.get_rating_stats()
        if stats['total'] > 0:
            dynamic_score = round(stats['average'] * 5)
            dynamic_grade = grade_from_score(dynamic_score)
        else:
            dynamic_score = None
            dynamic_grade = None
        return {
            'id': self.id,
            'barcode': self.barcode,
            'name': self.name,
            'brand': self.brand,
            'category': self.category_obj.name if self.category_obj else None,
            'category_id': self.category_id,
            'category_slug': self.category_obj.slug if self.category_obj else None,
            'image_url': self.image_url,
            'ingredients': self.ingredients,
            'packaging_type': self.packaging_type,
            'packaging_recyclable': self.packaging_recyclable,
            'origin': self.origin,
            'description': self.description,
            'eco_score': dynamic_score,
            'eco_grade': dynamic_grade,
            'additives': self.additives,
            'reviews_count': stats['total']
        }
    
    def is_liked_by(self, user_id):
        if not user_id:
            return False
        return Like.query.filter_by(user_id=user_id, target_type='product', target_id=self.id).first() is not None

    def like_count(self):
        return Like.query.filter_by(target_type='product', target_id=self.id).count()

    def get_rating_stats(self):
        reviews = self.reviews
        if not reviews:
            return {'total': 0, 'average': 0, 'grade': '—', 'factors': {}}
        
        total = len(reviews)
        avg_taste = sum(r.taste_score for r in reviews) / total
        avg_ingredients = sum(r.ingredients_score for r in reviews) / total
        avg_packaging = sum(r.packaging_score for r in reviews) / total
        avg_value = sum(r.value_score for r in reviews) / total
        avg_overall = sum(r.overall_score for r in reviews) / total
        average = (avg_taste + avg_ingredients + avg_packaging + avg_value + avg_overall) / 5
        score = round(average * 5)
        
        return {
            'total': total,
            'average': round(average, 1),
            'grade': grade_from_score(score),
            'score': score,
            'factors': {
                'taste': round(avg_taste, 1),
                'ingredients': round(avg_ingredients, 1),
                'packaging': round(avg_packaging, 1),
                'value': round(avg_value, 1),
                'overall': round(avg_overall, 1)
            }
        }
    
    def get_tags(self):
        stats = self.get_rating_stats()
        if stats['total'] == 0:
            return []
        tags = []
        factors = stats['factors']
        avg = stats['average']
        if avg >= 17:
            tags.append({'text': 'Отличный выбор!', 'type': 'success'})
        elif avg >= 14:
            tags.append({'text': 'Хороший выбор', 'type': 'good'})
        elif avg <= 8:
            tags.append({'text': 'Не рекомендуется', 'type': 'bad'})
        if factors['taste'] >= 16:
            tags.append({'text': 'Потрясающий вкус', 'type': 'success'})
        if factors['ingredients'] >= 16:
            tags.append({'text': 'Натуральный состав', 'type': 'success'})
        if factors['packaging'] >= 16:
            tags.append({'text': 'Экологичная упаковка', 'type': 'success'})
        if factors['value'] >= 16:
            tags.append({'text': 'Лучшее соотношение цена/качество', 'type': 'success'})
        if factors['ingredients'] <= 6:
            tags.append({'text': 'Много добавок', 'type': 'warning'})
        if factors['packaging'] <= 6:
            tags.append({'text': 'Неперерабатываемая упаковка', 'type': 'warning'})
        if factors['taste'] <= 6:
            tags.append({'text': 'Спорный вкус', 'type': 'warning'})
        return tags

class BlogPost(db.Model):
    __tablename__ = 'blog_posts'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(200), unique=True, nullable=False)
    content = db.Column(db.Text, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    category = db.Column(db.String(50))
    image_url = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())
    
    likes = db.relationship('Like', primaryjoin="and_(Like.target_type=='blog', Like.target_id==foreign(BlogPost.id))", lazy=True, viewonly=True)
    
    def like_count(self):
        return Like.query.filter_by(target_type='blog', target_id=self.id).count()
    
    def comment_count(self):
        return Comment.query.filter_by(target_type='blog', target_id=self.id).count()
    
    def is_liked_by(self, user_id):
        if not user_id:
            return False
        return Like.query.filter_by(user_id=user_id, target_type='blog', target_id=self.id).first() is not None
    
    def helpful_count(self):
        return HelpfulVote.query.filter_by(target_type='blog', target_id=self.id).count()
    
    def is_helpful_by(self, user_id):
        if not user_id:
            return False
        return HelpfulVote.query.filter_by(user_id=user_id, target_type='blog', target_id=self.id).first() is not None

class Recipe(db.Model):
    __tablename__ = 'recipes'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(200), unique=True, nullable=False)
    description = db.Column(db.Text)
    instructions = db.Column(db.Text)
    image_url = db.Column(db.String(500))
    tags = db.Column(db.String(200))
    calories = db.Column(db.Integer, nullable=True)
    eco_score = db.Column(db.Integer, default=50)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())
    
    likes = db.relationship('Like', primaryjoin="and_(Like.target_type=='recipe', Like.target_id==foreign(Recipe.id))", lazy=True, viewonly=True)
    
    def like_count(self):
        return Like.query.filter_by(target_type='recipe', target_id=self.id).count()
    
    def comment_count(self):
        return Comment.query.filter_by(target_type='recipe', target_id=self.id).count()
    
    def is_liked_by(self, user_id):
        if not user_id:
            return False
        return Like.query.filter_by(user_id=user_id, target_type='recipe', target_id=self.id).first() is not None
    
    def get_ingredients_list(self):
        return RecipeIngredient.query.filter_by(recipe_id=self.id).all()
    
    def helpful_count(self):
        return HelpfulVote.query.filter_by(target_type='recipe', target_id=self.id).count()
    
    def is_helpful_by(self, user_id):
        if not user_id:
            return False
        return HelpfulVote.query.filter_by(user_id=user_id, target_type='recipe', target_id=self.id).first() is not None

class RecipeIngredient(db.Model):
    __tablename__ = 'recipe_ingredients'
    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'))
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=True)
    custom_name = db.Column(db.String(200))
    quantity = db.Column(db.String(100))
    
    recipe = db.relationship('Recipe', backref='ingredient_links')
    # product relationship is defined in Product class

class Comment(db.Model):
    __tablename__ = 'comments'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    target_type = db.Column(db.String(20))  # 'blog', 'recipe', 'product'
    target_id = db.Column(db.Integer)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    
    def helpful_count(self):
        return HelpfulVote.query.filter_by(target_type='comment', target_id=self.id).count()
    
    def is_helpful_by(self, user_id):
        if not user_id:
            return False
        return HelpfulVote.query.filter_by(user_id=user_id, target_type='comment', target_id=self.id).first() is not None

class Like(db.Model):
    __tablename__ = 'likes'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    target_type = db.Column(db.String(20))  # 'blog', 'recipe', 'product'
    target_id = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    
    __table_args__ = (db.UniqueConstraint('user_id', 'target_type', 'target_id', name='unique_like'),)

class ProductReview(db.Model):
    __tablename__ = 'product_reviews'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    taste_score = db.Column(db.Integer, default=10)  # 1-20
    ingredients_score = db.Column(db.Integer, default=10)  # 1-20
    packaging_score = db.Column(db.Integer, default=10)  # 1-20
    value_score = db.Column(db.Integer, default=10)  # 1-20
    overall_score = db.Column(db.Integer, default=10)  # 1-20
    review_text = db.Column(db.Text)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    
    __table_args__ = (db.UniqueConstraint('user_id', 'product_id', name='unique_review'),)
    
    def total_score(self):
        return self.taste_score + self.ingredients_score + self.packaging_score + self.value_score + self.overall_score

class Notification(db.Model):
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    type = db.Column(db.String(30), default='system')  # system, comment, like, review
    title = db.Column(db.String(200))
    message = db.Column(db.Text)
    link = db.Column(db.String(500))
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    
    def to_dict(self):
        return {
            'id': self.id,
            'type': self.type,
            'title': self.title,
            'message': self.message,
            'link': self.link,
            'is_read': self.is_read,
            'created_at': self.created_at.strftime('%d.%m.%Y %H:%M') if self.created_at else ''
        }

class HelpfulVote(db.Model):
    __tablename__ = 'helpful_votes'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    target_type = db.Column(db.String(20))  # 'comment', 'blog', 'recipe'
    target_id = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    
    __table_args__ = (db.UniqueConstraint('user_id', 'target_type', 'target_id', name='unique_helpful_vote'),)

# ===================== HELPERS =====================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Пожалуйста, войдите в систему', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def dev_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Пожалуйста, войдите в систему', 'warning')
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user or not user.is_dev:
            flash('Доступ запрещен', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def get_current_user():
    if 'user_id' in session:
        return User.query.get(session['user_id'])
    return None

def generate_public_id():
    return 'USR-' + str(uuid.uuid4().int)[:5]

def generate_verification_code():
    return ''.join([str(random.randint(0, 9)) for _ in range(6)])

def grade_from_score(score):
    if score >= 95: return 'A+'
    if score >= 90: return 'A'
    if score >= 85: return 'A-'
    if score >= 80: return 'B+'
    if score >= 75: return 'B'
    if score >= 70: return 'B-'
    if score >= 65: return 'C+'
    if score >= 60: return 'C'
    if score >= 55: return 'D'
    if score >= 50: return 'E'
    return 'F'

def create_slug(title, model, existing_id=None):
    base = python_slugify(title, max_length=50)
    slug = base
    counter = 1
    while True:
        query = model.query.filter_by(slug=slug)
        if existing_id:
            query = query.filter(model.id != existing_id)
        if not query.first():
            break
        slug = f"{base}-{counter}"
        counter += 1
    return slug

def save_uploaded_file(file, folder):
    if not file or file.filename == '':
        return None
    ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else 'jpg'
    if ext not in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
        return None
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], folder, filename)
    file.save(filepath)
    return f'/static/uploads/{folder}/{filename}'

def create_notification(user_id, type, title, message, link=None):
    if not user_id:
        return
    n = Notification(user_id=user_id, type=type, title=title, message=message, link=link)
    db.session.add(n)
    db.session.commit()

@app.context_processor
def inject_user():
    user = get_current_user()
    unread_count = 0
    if user:
        unread_count = Notification.query.filter_by(user_id=user.id, is_read=False).count()
    return {'current_user': user, 'unread_count': unread_count}

# ===================== AUTH ROUTES =====================

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        
        if not username or not email or not password:
            flash('Все поля обязательны для заполнения', 'error')
            return render_template('register.html')
        
        if len(username) < 3 or len(username) > 50:
            flash('Имя пользователя должно быть от 3 до 50 символов', 'error')
            return render_template('register.html')
        
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            flash('Имя пользователя может содержать только буквы, цифры и подчеркивания', 'error')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Пароль должен быть не менее 6 символов', 'error')
            return render_template('register.html')
        
        if password != confirm:
            flash('Пароли не совпадают', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(username=username).first():
            flash('Имя пользователя уже занято', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Этот email уже зарегистрирован', 'error')
            return render_template('register.html')
        
        code = generate_verification_code()
        user = User(
            public_id=generate_public_id(),
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            verification_code=code,
            verification_expires=datetime.utcnow() + timedelta(hours=24)
        )
        db.session.add(user)
        db.session.flush()
        
        # Create default settings
        settings = UserSettings(user_id=user.id)
        db.session.add(settings)
        db.session.commit()
        
        session['pending_user_id'] = user.id
        session['verification_code'] = code  # For prototype: shown in UI
        
        flash('Регистрация почти завершена! Подтвердите email.', 'success')
        return redirect(url_for('verify_email'))
    
    return render_template('register.html')

@app.route('/verify', methods=['GET', 'POST'])
def verify_email():
    user_id = session.get('pending_user_id')
    if not user_id:
        return redirect(url_for('register'))
    
    user = User.query.get(user_id)
    if not user:
        return redirect(url_for('register'))
    
    if request.method == 'POST':
        code = request.form.get('code', '').strip()
        
        if user.verification_code == code and user.verification_expires > datetime.utcnow():
            user.email_verified = True
            user.verification_code = None
            user.verification_expires = None
            db.session.commit()
            
            session.pop('pending_user_id', None)
            session.pop('verification_code', None)
            session['user_id'] = user.id
            
            flash('Email подтвержден! Добро пожаловать!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Неверный код или срок действия истек', 'error')
    
    return render_template('verify.html', user=user, code=session.get('verification_code'))

@app.route('/resend-code')
def resend_code():
    user_id = session.get('pending_user_id')
    if not user_id:
        return redirect(url_for('register'))
    
    user = User.query.get(user_id)
    if user:
        user.verification_code = generate_verification_code()
        user.verification_expires = datetime.utcnow() + timedelta(hours=24)
        db.session.commit()
        session['verification_code'] = user.verification_code
        flash('Новый код отправлен', 'success')
    
    return redirect(url_for('verify_email'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        user = User.query.filter(
            db.or_(User.username == username, User.email == username.lower())
        ).first()
        
        if user and check_password_hash(user.password_hash, password):
            if not user.email_verified:
                session['pending_user_id'] = user.id
                session['verification_code'] = user.verification_code
                flash('Подтвердите email перед входом', 'warning')
                return redirect(url_for('verify_email'))
            
            session['user_id'] = user.id
            flash(f'Добро пожаловать, {user.username}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Неверное имя пользователя или пароль', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))

# ===================== PROFILE ROUTES =====================

@app.route('/profile/<username>')
def profile(username):
    user = User.query.filter_by(username=username).first_or_404()
    
    if user.settings and not user.settings.profile_visible:
        if not get_current_user() or get_current_user().id != user.id:
            abort(403)
    
    user_recipes = Recipe.query.filter_by(author_id=user.id).order_by(Recipe.created_at.desc()).all()
    user_posts = BlogPost.query.filter_by(author_id=user.id).order_by(BlogPost.created_at.desc()).all()
    
    return render_template('profile.html', user=user, recipes=user_recipes, posts=user_posts)

@app.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def profile_edit():
    user = get_current_user()
    
    if request.method == 'POST':
        user.bio = request.form.get('bio', '').strip()[:1000]
        user.phone = request.form.get('phone', '').strip()[:20]
        
        # Handle avatar upload
        if 'avatar' in request.files:
            avatar_url = save_uploaded_file(request.files['avatar'], 'avatars')
            if avatar_url:
                user.avatar_url = avatar_url
        
        # Handle cover upload
        if 'cover' in request.files:
            cover_url = save_uploaded_file(request.files['cover'], 'covers')
            if cover_url:
                user.cover_url = cover_url
        
        db.session.commit()
        flash('Профиль обновлен', 'success')
        return redirect(url_for('profile', username=user.username))
    
    return render_template('profile_edit.html', user=user)

@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    user = get_current_user()
    
    if not user.settings:
        user.settings = UserSettings(user_id=user.id)
        db.session.add(user.settings)
        db.session.commit()
    
    if request.method == 'POST':
        # Security settings
        user.settings.profile_visible = request.form.get('profile_visible') == 'on'
        user.settings.show_email = request.form.get('show_email') == 'on'
        user.settings.show_phone = request.form.get('show_phone') == 'on'
        user.settings.login_notifications = request.form.get('login_notifications') == 'on'
        
        # Notification settings
        user.settings.email_news = request.form.get('email_news') == 'on'
        user.settings.email_comments = request.form.get('email_comments') == 'on'
        user.settings.email_likes = request.form.get('email_likes') == 'on'
        
        # Password change
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if new_password:
            if not check_password_hash(user.password_hash, current_password):
                flash('Текущий пароль неверный', 'error')
                return redirect(url_for('settings'))
            if len(new_password) < 6:
                flash('Новый пароль должен быть не менее 6 символов', 'error')
                return redirect(url_for('settings'))
            if new_password != confirm_password:
                flash('Пароли не совпадают', 'error')
                return redirect(url_for('settings'))
            user.password_hash = generate_password_hash(new_password)
            flash('Пароль изменен', 'success')
        
        db.session.commit()
        flash('Настройки сохранены', 'success')
        return redirect(url_for('settings'))
    
    return render_template('settings.html', user=user)

# ===================== BLOG ROUTES =====================

@app.route('/blog')
def blog():
    posts = BlogPost.query.order_by(BlogPost.created_at.desc()).all()
    return render_template('blog.html', posts=posts)

@app.route('/blog/<slug>')
def blog_post(slug):
    post = BlogPost.query.filter_by(slug=slug).first_or_404()
    comments = Comment.query.filter_by(target_type='blog', target_id=post.id).order_by(Comment.created_at.desc()).all()
    return render_template('blog_post.html', post=post, comments=comments)

@app.route('/blog/create', methods=['GET', 'POST'])
@login_required
def blog_create():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        category = request.form.get('category', 'Общее').strip()
        
        if not title or not content:
            flash('Заголовок и содержание обязательны', 'error')
            return render_template('blog_create.html')
        
        slug = create_slug(title, BlogPost)
        image_url = None
        if 'image' in request.files:
            image_url = save_uploaded_file(request.files['image'], 'blog')
        
        post = BlogPost(
            title=title,
            slug=slug,
            content=content,
            author_id=session['user_id'],
            category=category,
            image_url=image_url
        )
        db.session.add(post)
        db.session.commit()
        
        flash('Статья опубликована!', 'success')
        return redirect(url_for('blog_post', slug=slug))
    
    return render_template('blog_create.html')

@app.route('/blog/<slug>/edit', methods=['GET', 'POST'])
@login_required
def blog_edit(slug):
    post = BlogPost.query.filter_by(slug=slug).first_or_404()
    
    if post.author_id != session['user_id']:
        abort(403)
    
    if request.method == 'POST':
        post.title = request.form.get('title', '').strip()
        post.content = request.form.get('content', '').strip()
        post.category = request.form.get('category', 'Общее').strip()
        
        if 'image' in request.files and request.files['image'].filename:
            image_url = save_uploaded_file(request.files['image'], 'blog')
            if image_url:
                post.image_url = image_url
        
        if request.form.get('remove_image') == 'on':
            post.image_url = None
        
        db.session.commit()
        flash('Статья обновлена', 'success')
        return redirect(url_for('blog_post', slug=post.slug))
    
    return render_template('blog_edit.html', post=post)

@app.route('/blog/<slug>/delete', methods=['POST'])
@login_required
def blog_delete(slug):
    post = BlogPost.query.filter_by(slug=slug).first_or_404()
    if post.author_id != session['user_id']:
        abort(403)
    
    # Delete associated comments and likes
    Comment.query.filter_by(target_type='blog', target_id=post.id).delete()
    Like.query.filter_by(target_type='blog', target_id=post.id).delete()
    HelpfulVote.query.filter_by(target_type='blog', target_id=post.id).delete()
    db.session.delete(post)
    db.session.commit()
    
    flash('Статья удалена', 'info')
    return redirect(url_for('blog'))

@app.route('/blog/<slug>/comment', methods=['POST'])
@login_required
def blog_comment(slug):
    post = BlogPost.query.filter_by(slug=slug).first_or_404()
    content = request.form.get('content', '').strip()
    
    if not content:
        flash('Комментарий не может быть пустым', 'error')
        return redirect(url_for('blog_post', slug=slug))
    
    comment = Comment(
        user_id=session['user_id'],
        target_type='blog',
        target_id=post.id,
        content=content
    )
    db.session.add(comment)
    db.session.commit()
    
    if post.author_id != session['user_id']:
        create_notification(post.author_id, 'comment', 'Новый комментарий', f'{get_current_user().username} прокомментировал вашу статью "{post.title}"', url_for('blog_post', slug=slug))
    
    return redirect(url_for('blog_post', slug=slug) + '#comments')

@app.route('/blog/<slug>/like', methods=['POST'])
@login_required
def blog_like(slug):
    post = BlogPost.query.filter_by(slug=slug).first_or_404()
    
    existing = Like.query.filter_by(user_id=session['user_id'], target_type='blog', target_id=post.id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({'liked': False, 'count': post.like_count()})
    else:
        like = Like(user_id=session['user_id'], target_type='blog', target_id=post.id)
        db.session.add(like)
        db.session.commit()
        if post.author_id != session['user_id']:
            create_notification(post.author_id, 'like', 'Новый лайк', f'{get_current_user().username} лайкнул вашу статью "{post.title}"', url_for('blog_post', slug=slug))
        return jsonify({'liked': True, 'count': post.like_count()})

# ===================== RECIPE ROUTES =====================

@app.route('/recipes')
def recipes():
    all_recipes = Recipe.query.order_by(Recipe.created_at.desc()).all()
    return render_template('recipes.html', recipes=all_recipes)

@app.route('/recipes/<slug>')
def recipe_detail(slug):
    recipe = Recipe.query.filter_by(slug=slug).first_or_404()
    comments = Comment.query.filter_by(target_type='recipe', target_id=recipe.id).order_by(Comment.created_at.desc()).all()
    ingredients = recipe.get_ingredients_list()
    return render_template('recipe.html', recipe=recipe, comments=comments, ingredients=ingredients)

@app.route('/recipes/create', methods=['GET', 'POST'])
@login_required
def recipe_create():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        instructions = request.form.get('instructions', '').strip()
        tags = request.form.get('tags', '').strip()
        calories = request.form.get('calories', '').strip()
        
        if not title or not instructions:
            flash('Название и инструкции обязательны', 'error')
            return render_template('recipe_create.html')
        
        slug = create_slug(title, Recipe)
        image_url = None
        if 'image' in request.files:
            image_url = save_uploaded_file(request.files['image'], 'recipes')
        
        recipe = Recipe(
            title=title,
            slug=slug,
            description=description,
            instructions=instructions,
            author_id=session['user_id'],
            tags=tags,
            calories=int(calories) if calories and calories.isdigit() else None,
            image_url=image_url
        )
        db.session.add(recipe)
        db.session.flush()
        
        # Handle ingredients
        ingredient_products = request.form.getlist('ingredient_product[]')
        ingredient_customs = request.form.getlist('ingredient_custom[]')
        ingredient_quantities = request.form.getlist('ingredient_quantity[]')
        
        for i in range(len(ingredient_products)):
            product_id = ingredient_products[i] if i < len(ingredient_products) else ''
            custom_name = ingredient_customs[i] if i < len(ingredient_customs) else ''
            quantity = ingredient_quantities[i] if i < len(ingredient_quantities) else ''
            
            if product_id or custom_name:
                ing = RecipeIngredient(
                    recipe_id=recipe.id,
                    product_id=int(product_id) if product_id else None,
                    custom_name=custom_name if not product_id else None,
                    quantity=quantity
                )
                db.session.add(ing)
        
        db.session.commit()
        flash('Рецепт создан!', 'success')
        return redirect(url_for('recipe_detail', slug=slug))
    
    categories = Category.query.all()
    products = Product.query.order_by(Product.name).all()
    return render_template('recipe_create.html', categories=categories, products=products)

@app.route('/recipes/<slug>/edit', methods=['GET', 'POST'])
@login_required
def recipe_edit(slug):
    recipe = Recipe.query.filter_by(slug=slug).first_or_404()
    
    if recipe.author_id != session['user_id']:
        abort(403)
    
    if request.method == 'POST':
        recipe.title = request.form.get('title', '').strip()
        recipe.description = request.form.get('description', '').strip()
        recipe.instructions = request.form.get('instructions', '').strip()
        recipe.tags = request.form.get('tags', '').strip()
        calories = request.form.get('calories', '').strip()
        recipe.calories = int(calories) if calories and calories.isdigit() else None
        
        if 'image' in request.files and request.files['image'].filename:
            image_url = save_uploaded_file(request.files['image'], 'recipes')
            if image_url:
                recipe.image_url = image_url
        
        if request.form.get('remove_image') == 'on':
            recipe.image_url = None
        
        # Update ingredients: remove old, add new
        RecipeIngredient.query.filter_by(recipe_id=recipe.id).delete()
        
        ingredient_products = request.form.getlist('ingredient_product[]')
        ingredient_customs = request.form.getlist('ingredient_custom[]')
        ingredient_quantities = request.form.getlist('ingredient_quantity[]')
        
        for i in range(len(ingredient_products)):
            product_id = ingredient_products[i] if i < len(ingredient_products) else ''
            custom_name = ingredient_customs[i] if i < len(ingredient_customs) else ''
            quantity = ingredient_quantities[i] if i < len(ingredient_quantities) else ''
            
            if product_id or custom_name:
                ing = RecipeIngredient(
                    recipe_id=recipe.id,
                    product_id=int(product_id) if product_id else None,
                    custom_name=custom_name if not product_id else None,
                    quantity=quantity
                )
                db.session.add(ing)
        
        db.session.commit()
        flash('Рецепт обновлен', 'success')
        return redirect(url_for('recipe_detail', slug=recipe.slug))
    
    categories = Category.query.all()
    products = Product.query.order_by(Product.name).all()
    return render_template('recipe_edit.html', recipe=recipe, categories=categories, products=products)

@app.route('/recipes/<slug>/delete', methods=['POST'])
@login_required
def recipe_delete(slug):
    recipe = Recipe.query.filter_by(slug=slug).first_or_404()
    if recipe.author_id != session['user_id']:
        abort(403)
    
    RecipeIngredient.query.filter_by(recipe_id=recipe.id).delete()
    Comment.query.filter_by(target_type='recipe', target_id=recipe.id).delete()
    Like.query.filter_by(target_type='recipe', target_id=recipe.id).delete()
    HelpfulVote.query.filter_by(target_type='recipe', target_id=recipe.id).delete()
    db.session.delete(recipe)
    db.session.commit()
    
    flash('Рецепт удален', 'info')
    return redirect(url_for('recipes'))

@app.route('/recipes/<slug>/comment', methods=['POST'])
@login_required
def recipe_comment(slug):
    recipe = Recipe.query.filter_by(slug=slug).first_or_404()
    content = request.form.get('content', '').strip()
    
    if not content:
        flash('Комментарий не может быть пустым', 'error')
        return redirect(url_for('recipe_detail', slug=slug))
    
    comment = Comment(
        user_id=session['user_id'],
        target_type='recipe',
        target_id=recipe.id,
        content=content
    )
    db.session.add(comment)
    db.session.commit()
    
    if recipe.author_id != session['user_id']:
        create_notification(recipe.author_id, 'comment', 'Новый комментарий', f'{get_current_user().username} прокомментировал ваш рецепт "{recipe.title}"', url_for('recipe_detail', slug=slug))
    
    return redirect(url_for('recipe_detail', slug=slug) + '#comments')

@app.route('/recipes/<slug>/like', methods=['POST'])
@login_required
def recipe_like(slug):
    recipe = Recipe.query.filter_by(slug=slug).first_or_404()
    
    existing = Like.query.filter_by(user_id=session['user_id'], target_type='recipe', target_id=recipe.id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({'liked': False, 'count': recipe.like_count()})
    else:
        like = Like(user_id=session['user_id'], target_type='recipe', target_id=recipe.id)
        db.session.add(like)
        db.session.commit()
        if recipe.author_id != session['user_id']:
            create_notification(recipe.author_id, 'like', 'Новый лайк', f'{get_current_user().username} лайкнул ваш рецепт "{recipe.title}"', url_for('recipe_detail', slug=slug))
        return jsonify({'liked': True, 'count': recipe.like_count()})

# ===================== PRODUCT ROUTES =====================

def update_product_eco_rating(product):
    stats = product.get_rating_stats()
    if stats['total'] > 0:
        product.eco_score = stats['score']
        product.eco_grade = stats['grade']
    else:
        product.eco_score = None
        product.eco_grade = None

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    alternatives = Product.query.filter(
        Product.category_id == product.category_id,
        Product.id != product.id,
        Product.eco_score != None
    ).order_by(Product.eco_score.desc()).limit(4).all()
    if len(alternatives) < 2:
        alternatives = Product.query.filter(
            Product.id != product.id,
            Product.eco_score != None
        ).order_by(Product.eco_score.desc()).limit(4).all()
    
    reviews = ProductReview.query.filter_by(product_id=product.id).order_by(ProductReview.created_at.desc()).all()
    user_review = None
    if 'user_id' in session:
        user_review = ProductReview.query.filter_by(product_id=product.id, user_id=session['user_id']).first()
    
    rating_stats = product.get_rating_stats()
    tags = product.get_tags()
    
    return render_template('product.html', product=product, alternatives=alternatives,
                          reviews=reviews, user_review=user_review, rating_stats=rating_stats, tags=tags)

@app.route('/product/<int:product_id>/review', methods=['POST'])
@login_required
def product_review(product_id):
    product = Product.query.get_or_404(product_id)
    
    taste = int(request.form.get('taste', 5))
    ingredients = int(request.form.get('ingredients', 5))
    packaging = int(request.form.get('packaging', 5))
    value = int(request.form.get('value', 5))
    overall = int(request.form.get('overall', 5))
    text = request.form.get('text', '').strip()
    
    # Clamp values 1-20 (UI sends 1-10, we multiply by 2)
    def clamp(v): return max(1, min(20, v * 2))
    
    existing = ProductReview.query.filter_by(product_id=product_id, user_id=session['user_id']).first()
    if existing:
        existing.taste_score = clamp(taste)
        existing.ingredients_score = clamp(ingredients)
        existing.packaging_score = clamp(packaging)
        existing.value_score = clamp(value)
        existing.overall_score = clamp(overall)
        existing.review_text = text
        flash('Отзыв обновлен', 'success')
    else:
        review = ProductReview(
            user_id=session['user_id'],
            product_id=product_id,
            taste_score=clamp(taste),
            ingredients_score=clamp(ingredients),
            packaging_score=clamp(packaging),
            value_score=clamp(value),
            overall_score=clamp(overall),
            review_text=text
        )
        db.session.add(review)
        flash('Отзыв добавлен', 'success')
    
    db.session.commit()
    update_product_eco_rating(product)
    db.session.commit()
    
    return redirect(url_for('product_detail', product_id=product_id))

@app.route('/product/<int:product_id>/like', methods=['POST'])
@login_required
def product_like(product_id):
    product = Product.query.get_or_404(product_id)
    
    existing = Like.query.filter_by(user_id=session['user_id'], target_type='product', target_id=product.id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        liked = False
    else:
        like = Like(user_id=session['user_id'], target_type='product', target_id=product.id)
        db.session.add(like)
        db.session.commit()
        liked = True
    
    count = Like.query.filter_by(target_type='product', target_id=product.id).count()
    return jsonify({'liked': liked, 'count': count})

# ===================== MAIN ROUTES =====================

@app.route('/')
def index():
    # Sort by dynamic eco score using cached values
    top_products = Product.query.filter(Product.eco_score != None).order_by(Product.eco_score.desc()).limit(6).all()
    categories = Category.query.all()
    latest_posts = BlogPost.query.order_by(BlogPost.created_at.desc()).limit(3).all()
    latest_recipes = Recipe.query.order_by(Recipe.created_at.desc()).limit(3).all()
    return render_template('index.html', top_products=top_products, categories=categories, 
                          latest_posts=latest_posts, latest_recipes=latest_recipes)

@app.route('/scanner')
def scanner():
    return render_template('scanner.html')

@app.route('/catalog')
def catalog():
    category = request.args.get('category')
    search = request.args.get('search', '')
    query = Product.query
    if category:
        cat = Category.query.filter_by(slug=category).first()
        if cat:
            query = query.filter_by(category_id=cat.id)
    if search:
        query = query.filter(Product.name.ilike(f'%{search}%'))
    products = query.order_by(Product.eco_score.desc().nullslast()).all()
    categories = Category.query.all()
    return render_template('catalog.html', products=products, categories=categories, active_category=category, search=search)

# ===================== API ROUTES =====================

@app.route('/api/scan/<barcode>')
def api_scan(barcode):
    product = Product.query.filter_by(barcode=barcode).first()
    if product:
        return jsonify({'found': True, 'product': product.to_dict()})
    product = Product.query.filter(Product.barcode.like(f'%{barcode}%')).first()
    if product:
        return jsonify({'found': True, 'product': product.to_dict()})
    return jsonify({'found': False, 'message': 'Товар не найден в базе данных'}), 404

@app.route('/api/products')
def api_products():
    products = Product.query.all()
    return jsonify([p.to_dict() for p in products])

@app.route('/api/categories')
def api_categories():
    cats = Category.query.all()
    return jsonify([{'id': c.id, 'name': c.name, 'slug': c.slug, 'description': c.description, 'icon': c.icon} for c in cats])

@app.route('/api/recommendations/<int:product_id>')
def api_recommendations(product_id):
    product = Product.query.get_or_404(product_id)
    recs = Product.query.filter(
        Product.category_id == product.category_id,
        Product.id != product.id
    ).order_by(Product.eco_score.desc().nullslast()).limit(5).all()
    return jsonify([p.to_dict() for p in recs])

@app.route('/api/products/by-category/<int:category_id>')
def api_products_by_category(category_id):
    products = Product.query.filter_by(category_id=category_id).order_by(Product.name).all()
    return jsonify([{'id': p.id, 'name': p.name, 'brand': p.brand} for p in products])

# ===================== NOTIFICATIONS API =====================

@app.route('/api/notifications')
@login_required
def api_notifications():
    user = get_current_user()
    notifs = Notification.query.filter_by(user_id=user.id).order_by(Notification.created_at.desc()).limit(20).all()
    return jsonify([n.to_dict() for n in notifs])

@app.route('/api/notifications/<int:notification_id>/read', methods=['POST'])
@login_required
def api_notification_read(notification_id):
    user = get_current_user()
    n = Notification.query.filter_by(id=notification_id, user_id=user.id).first_or_404()
    n.is_read = True
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/notifications/read-all', methods=['POST'])
@login_required
def api_notifications_read_all():
    user = get_current_user()
    Notification.query.filter_by(user_id=user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/notifications/unread-count')
@login_required
def api_notifications_unread_count():
    user = get_current_user()
    count = Notification.query.filter_by(user_id=user.id, is_read=False).count()
    return jsonify({'count': count})

# ===================== HELPFUL VOTES API =====================

@app.route('/api/helpful/<target_type>/<int:target_id>', methods=['POST'])
@login_required
def api_toggle_helpful(target_type, target_id):
    user_id = session['user_id']
    existing = HelpfulVote.query.filter_by(user_id=user_id, target_type=target_type, target_id=target_id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        voted = False
    else:
        vote = HelpfulVote(user_id=user_id, target_type=target_type, target_id=target_id)
        db.session.add(vote)
        db.session.commit()
        voted = True
    
    count = HelpfulVote.query.filter_by(target_type=target_type, target_id=target_id).count()
    return jsonify({'voted': voted, 'count': count})

# ===================== DEV DASHBOARD =====================

@app.route('/dev')
@dev_required
def dev_dashboard():
    categories = Category.query.all()
    return render_template('dev_dashboard.html', categories=categories)

@app.route('/api/dev/products', methods=['GET'])
@dev_required
def api_dev_products_list():
    search = request.args.get('search', '').strip()
    category_id = request.args.get('category_id', '').strip()
    query = Product.query
    if search:
        query = query.filter(
            db.or_(
                Product.name.ilike(f'%{search}%'),
                Product.barcode.ilike(f'%{search}%')
            )
        )
    if category_id and category_id.isdigit():
        query = query.filter_by(category_id=int(category_id))
    products = query.order_by(Product.created_at.desc()).all()
    return jsonify([p.to_dict() for p in products])

@app.route('/api/dev/products', methods=['POST'])
@dev_required
def api_dev_product_create():
    data = request.form
    barcode = data.get('barcode', '').strip()
    name = data.get('name', '').strip()
    brand = data.get('brand', '').strip()
    category_id = data.get('category_id', '').strip()
    ingredients = data.get('ingredients', '').strip()
    packaging_type = data.get('packaging_type', '').strip()
    packaging_recyclable = data.get('packaging_recyclable') == 'on'
    origin = data.get('origin', '').strip()
    description = data.get('description', '').strip()
    additives = data.get('additives', '').strip()
    
    if not barcode or not name:
        return jsonify({'success': False, 'error': 'Штрихкод и название обязательны'}), 400
    
    if Product.query.filter_by(barcode=barcode).first():
        return jsonify({'success': False, 'error': 'Товар с таким штрихкодом уже существует'}), 400
    
    image_url = None
    if 'image' in request.files and request.files['image'].filename:
        image_url = save_uploaded_file(request.files['image'], 'products')
    
    product = Product(
        barcode=barcode,
        name=name,
        brand=brand,
        category_id=int(category_id) if category_id and category_id.isdigit() else None,
        ingredients=ingredients,
        packaging_type=packaging_type,
        packaging_recyclable=packaging_recyclable,
        origin=origin,
        description=description,
        additives=additives,
        image_url=image_url
    )
    db.session.add(product)
    db.session.commit()
    return jsonify({'success': True, 'product': product.to_dict()})

@app.route('/api/dev/products/<int:product_id>', methods=['GET'])
@dev_required
def api_dev_product_get(product_id):
    product = Product.query.get_or_404(product_id)
    return jsonify(product.to_dict())

@app.route('/api/dev/products/<int:product_id>', methods=['PUT'])
@dev_required
def api_dev_product_update(product_id):
    product = Product.query.get_or_404(product_id)
    data = request.get_json() or {}
    
    if 'barcode' in data:
        existing = Product.query.filter_by(barcode=data['barcode']).first()
        if existing and existing.id != product_id:
            return jsonify({'success': False, 'error': 'Штрихкод уже занят'}), 400
        product.barcode = data['barcode']
    if 'name' in data:
        product.name = data['name']
    if 'brand' in data:
        product.brand = data['brand']
    if 'category_id' in data:
        product.category_id = data['category_id']
    if 'ingredients' in data:
        product.ingredients = data['ingredients']
    if 'packaging_type' in data:
        product.packaging_type = data['packaging_type']
    if 'packaging_recyclable' in data:
        product.packaging_recyclable = bool(data['packaging_recyclable'])
    if 'origin' in data:
        product.origin = data['origin']
    if 'description' in data:
        product.description = data['description']
    if 'additives' in data:
        product.additives = data['additives']
    
    db.session.commit()
    return jsonify({'success': True, 'product': product.to_dict()})

@app.route('/api/dev/products/<int:product_id>', methods=['DELETE'])
@dev_required
def api_dev_product_delete(product_id):
    product = Product.query.get_or_404(product_id)
    # Clean up related data
    ProductReview.query.filter_by(product_id=product.id).delete()
    Like.query.filter_by(target_type='product', target_id=product.id).delete()
    RecipeIngredient.query.filter_by(product_id=product.id).delete()
    db.session.delete(product)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/dev/products/<int:product_id>/image', methods=['POST'])
@dev_required
def api_dev_product_image(product_id):
    product = Product.query.get_or_404(product_id)
    if 'image' in request.files and request.files['image'].filename:
        image_url = save_uploaded_file(request.files['image'], 'products')
        if image_url:
            product.image_url = image_url
            db.session.commit()
            return jsonify({'success': True, 'image_url': image_url})
    return jsonify({'success': False, 'error': 'Не удалось загрузить изображение'}), 400

# ===================== ERROR HANDLERS =====================

@app.errorhandler(404)
def not_found(e):
    return render_template('base.html'), 404

@app.errorhandler(403)
def forbidden(e):
    flash('Доступ запрещен', 'error')
    return redirect(url_for('index'))

# ===================== INIT & MIGRATIONS =====================

def ensure_migrations():
    """Ensure SQLite columns exist for backward compatibility."""
    db_path = os.path.join(app.instance_path, 'ecotrack.db')
    if not os.path.exists(db_path):
        return
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    
    def add_column(table, col, def_type):
        try:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {col} {def_type}")
            conn.commit()
        except sqlite3.OperationalError as e:
            if 'duplicate column' not in str(e).lower():
                raise
    
    add_column('users', 'is_dev', 'INTEGER DEFAULT 0')
    add_column('recipes', 'calories', 'INTEGER')
    add_column('products', 'image_url', 'TEXT')
    
    # Check if notifications table exists
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='notifications'")
    if not cur.fetchone():
        db.create_all()
    
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='helpful_votes'")
    if not cur.fetchone():
        db.create_all()
    
    conn.close()

def init_db():
    with app.app_context():
        db.create_all()
        from init_db import seed_data
        seed_data()

if __name__ == '__main__':
    os.makedirs(app.instance_path, exist_ok=True)
    db_path = os.path.join(app.instance_path, 'ecotrack.db')
    if not os.path.exists(db_path):
        init_db()
    else:
        with app.app_context():
            ensure_migrations()
            db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
