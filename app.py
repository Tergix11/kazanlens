"""
KazanLens — аренда фото-видео техники
Flask + MySQL веб-приложение
"""

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import pymysql
import pymysql.cursors
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
from datetime import datetime, date
import time
import os
import secrets

app = Flask(__name__)
# БАГ 1 исправлен: используем стойкий секрет из env; генерируем случайный если не задан
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)

# ─── Конфигурация загрузки файлов ────────────────────────────────────────────
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads', 'products')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5 МБ

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_db():
    """Универсальное подключение к БД"""
    # 1. Railway: используем DATABASE_URL (самый надёжный способ)
    database_url = os.environ.get('DATABASE_URL')
    if database_url:
        # Пример: mysql://user:password@host:port/dbname
        return pymysql.connect(
            uri=database_url,
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False
        )

    # 2. Альтернатива — отдельные переменные Railway
    db_config = {
        'host': os.environ.get('MYSQL_HOST') or os.environ.get('MYSQLHOST') or 'localhost',
        'port': int(os.environ.get('MYSQL_PORT') or os.environ.get('MYSQLPORT') or 3306),
        'user': os.environ.get('MYSQL_USER') or os.environ.get('MYSQLUSER') or 'root',
        'password': os.environ.get('MYSQL_PASSWORD') or os.environ.get('MYSQLPASSWORD') or '',
        'database': os.environ.get('MYSQL_DATABASE') or os.environ.get('MYSQLDATABASE') or 'kazanlens',
        'charset': 'utf8mb4',
        'cursorclass': pymysql.cursors.DictCursor,
        'autocommit': False,
    }
    return pymysql.connect(**db_config)

# ─── CSRF-защита ─────────────────────────────────────────────────────────────
# БАГ 3 исправлен: генерируем CSRF-токен в сессии и проверяем на POST-запросах

def generate_csrf_token():
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_hex(32)
    return session['csrf_token']

def check_csrf():
    """Проверяет CSRF-токен. Вызывать в POST-обработчиках."""
    token = request.form.get('csrf_token') or request.headers.get('X-CSRF-Token')
    if not token or token != session.get('csrf_token'):
        flash('Ошибка безопасности. Попробуйте снова.', 'error')
        return False
    return True

# Делаем csrf_token доступным во всех шаблонах
app.jinja_env.globals['csrf_token'] = generate_csrf_token

# ─── Декораторы доступа ──────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user' not in session:
            flash('Необходима авторизация', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user' not in session or session['user']['role'] != 'admin':
            flash('Доступ запрещён', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated

# ─── Главная страница ────────────────────────────────────────────────────────
@app.route('/')
def index():
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT * FROM products WHERE in_stock=1 ORDER BY id LIMIT 6")
            popular = cur.fetchall()
    finally:
        db.close()
    return render_template('index.html', popular=popular)

# ─── Каталог ────────────────────────────────────────────────────────────────
@app.route('/catalog')
def catalog():
    db = get_db()
    try:
        category = request.args.get('category', '')
        with db.cursor() as cur:
            if category:
                cur.execute("SELECT * FROM products WHERE category=%s ORDER BY id", (category,))
            else:
                cur.execute("SELECT * FROM products ORDER BY id")
            products = cur.fetchall()
    finally:
        db.close()
    return render_template('catalog.html', products=products, current_category=category)

# ─── Контакты ────────────────────────────────────────────────────────────────
# БАГ 4 исправлен: сохраняем сообщение в БД + CSRF
@app.route('/contacts', methods=['GET', 'POST'])
def contacts():
    if request.method == 'POST':
        if not check_csrf():
            return redirect(url_for('contacts'))
        name  = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        text  = request.form.get('message', '').strip()
        if not name or not phone or not text:
            flash('Заполните все поля', 'error')
            return redirect(url_for('contacts'))
        db = get_db()
        try:
            with db.cursor() as cur:
                cur.execute(
                    "INSERT INTO messages (name, phone, message) VALUES (%s, %s, %s)",
                    (name, phone, text)
                )
            db.commit()
        except Exception:
            db.rollback()
        finally:
            db.close()
        flash('Сообщение отправлено! Мы свяжемся с вами.', 'success')
        return redirect(url_for('contacts'))
    return render_template('contacts.html')

# ─── Регистрация ─────────────────────────────────────────────────────────────
@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user' in session:
        return redirect(url_for('index'))
    if request.method == 'POST':
        if not check_csrf():
            return render_template('register.html')
        name     = request.form.get('name', '').strip()
        email    = request.form.get('email', '').strip().lower()
        phone    = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm_password', '')

        if not name or not email or not password:
            flash('Заполните обязательные поля', 'error')
            return render_template('register.html')
        if len(password) < 6:
            flash('Пароль должен содержать минимум 6 символов', 'error')
            return render_template('register.html')
        if password != confirm:
            flash('Пароли не совпадают', 'error')
            return render_template('register.html')

        db = get_db()
        try:
            with db.cursor() as cur:
                cur.execute("SELECT id FROM users WHERE email=%s", (email,))
                if cur.fetchone():
                    flash('Пользователь с таким email уже существует', 'error')
                    return render_template('register.html')
                hashed = generate_password_hash(password)
                cur.execute(
                    "INSERT INTO users (name, email, password, phone) VALUES (%s,%s,%s,%s)",
                    (name, email, hashed, phone or None)
                )
            db.commit()
        except Exception:
            db.rollback()
            flash('Ошибка при регистрации. Попробуйте снова.', 'error')
            return render_template('register.html')
        finally:
            db.close()
        flash('Регистрация успешна! Войдите в аккаунт.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

# ─── Вход ────────────────────────────────────────────────────────────────────
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user' in session:
        return redirect(url_for('index'))
    if request.method == 'POST':
        if not check_csrf():
            return render_template('login.html')
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        db = get_db()
        try:
            with db.cursor() as cur:
                cur.execute("SELECT * FROM users WHERE email=%s", (email,))
                user = cur.fetchone()
        finally:
            db.close()
        if user and check_password_hash(user['password'], password):
            session['user'] = {
                'id':         user['id'],
                'name':       user['name'],
                'email':      user['email'],
                'phone':      user['phone'],
                'role':       user['role'],
                'created_at': str(user['created_at'])
            }
            flash(f"Добро пожаловать, {user['name']}!", 'success')
            next_url = request.args.get('next')
            return redirect(next_url if next_url else url_for('index'))
        flash('Неверный email или пароль', 'error')
    return render_template('login.html')

# ─── Выход ───────────────────────────────────────────────────────────────────
@app.route('/logout')
def logout():
    session.clear()
    flash('Вы вышли из аккаунта', 'success')
    return redirect(url_for('index'))

# ─── Личный кабинет ──────────────────────────────────────────────────────────
@app.route('/profile')
@login_required
def profile():
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("""
                SELECT o.*, GROUP_CONCAT(
                    CONCAT(oi.product_name, ' (', oi.quantity, ' дн.)')
                    SEPARATOR ', '
                ) AS items_str
                FROM orders o
                LEFT JOIN order_items oi ON oi.order_id = o.id
                WHERE o.user_id = %s
                GROUP BY o.id
                ORDER BY o.created_at DESC
            """, (session['user']['id'],))
            orders = cur.fetchall()
    finally:
        db.close()
    # Преобразуем даты в строки для шаблона
    for o in orders:
        if hasattr(o['start_date'], 'strftime'):
            o['start_date'] = o['start_date'].strftime('%d.%m.%Y')
        if hasattr(o['end_date'], 'strftime'):
            o['end_date'] = o['end_date'].strftime('%d.%m.%Y')
        o['subtotal']    = float(o['subtotal'])
        o['deposit_sum'] = float(o['deposit_sum'])
    return render_template('profile.html', orders=orders)

# ─── Корзина ─────────────────────────────────────────────────────────────────
@app.route('/cart')
def cart():
    return render_template('cart.html')

# ─── Оформление заказа (API) ─────────────────────────────────────────────────
# БАГ 5 исправлен: явная транзакция — оба INSERT атомарны
@app.route('/api/order', methods=['POST'])
@login_required
def place_order():
    data = request.get_json()
    if not data or not data.get('items'):
        return jsonify({'error': 'Корзина пуста'}), 400

    items      = data['items']
    start_date = data.get('startDate')
    end_date   = data.get('endDate')
    comment    = data.get('comment', '')

    if not start_date or not end_date:
        return jsonify({'error': 'Укажите даты аренды'}), 400

    # Валидация дат
    try:
        sd = date.fromisoformat(start_date)
        ed = date.fromisoformat(end_date)
        if ed < sd:
            return jsonify({'error': 'Дата окончания не может быть раньше начала'}), 400
        if sd < date.today():
            return jsonify({'error': 'Дата начала не может быть в прошлом'}), 400
    except ValueError:
        return jsonify({'error': 'Неверный формат дат'}), 400

    subtotal    = sum(i['price'] * i['quantity'] for i in items)
    deposit_sum = sum(i.get('deposit', 0) for i in items)
    order_number = f"KZ-{int(time.time() * 1000)}"
    user = session['user']

    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("""
                INSERT INTO orders
                  (order_number, user_id, user_name, user_phone, user_email,
                   start_date, end_date, subtotal, deposit_sum, comment, status)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'new')
            """, (order_number, user['id'], user['name'],
                  user.get('phone', ''), user['email'],
                  start_date, end_date, subtotal, deposit_sum, comment))
            order_id = cur.lastrowid
            for item in items:
                cur.execute("""
                    INSERT INTO order_items
                      (order_id, product_id, product_name, quantity, price)
                    VALUES (%s,%s,%s,%s,%s)
                """, (order_id, item['id'], item['name'], item['quantity'], item['price']))
        # Оба INSERT в одной транзакции
        db.commit()
    except Exception as e:
        db.rollback()
        return jsonify({'error': 'Ошибка при создании заказа. Попробуйте снова.'}), 500
    finally:
        db.close()
    return jsonify({'success': True, 'orderNumber': order_number})

# ─── API: Товары ──────────────────────────────────────────────────────────────
@app.route('/api/products')
def api_products():
    db = get_db()
    try:
        with db.cursor() as cur:
            category = request.args.get('category')
            if category:
                cur.execute("SELECT * FROM products WHERE category=%s ORDER BY id", (category,))
            else:
                cur.execute("SELECT * FROM products ORDER BY id")
            products = cur.fetchall()
    finally:
        db.close()
    for p in products:
        p['price']    = float(p['price'])
        p['deposit']  = float(p['deposit'])
        p['in_stock'] = bool(p['in_stock'])
        p['image_url'] = p.get('image_url') or ''
    return jsonify(products)

# ─── АДМИН-ПАНЕЛЬ ────────────────────────────────────────────────────────────
@app.route('/admin')
@admin_required
def admin():
    return render_template('admin.html')

@app.route('/api/admin/stats')
@admin_required
def admin_stats():
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total FROM orders")
            total = cur.fetchone()['total']
            cur.execute("SELECT COALESCE(SUM(subtotal),0) AS revenue FROM orders")
            revenue = float(cur.fetchone()['revenue'])
            cur.execute("SELECT COUNT(*) AS active FROM orders WHERE status != 'completed'")
            active = cur.fetchone()['active']
            cur.execute("SELECT COUNT(*) AS cnt FROM products")
            products_count = cur.fetchone()['cnt']
            # Сообщения из контактной формы
            cur.execute("SELECT COUNT(*) AS msgs FROM messages WHERE is_read=0")
            unread_msgs = cur.fetchone()['msgs']
    finally:
        db.close()
    return jsonify({
        'total': total,
        'revenue': revenue,
        'active': active,
        'products': products_count,
        'unread_messages': unread_msgs,
    })

@app.route('/api/admin/orders')
@admin_required
def admin_orders():
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("""
                SELECT o.id, o.order_number, o.user_name, o.user_phone, o.user_email,
                       o.start_date, o.end_date, o.subtotal, o.deposit_sum,
                       o.status, o.created_at,
                       COUNT(oi.id) AS items_count
                FROM orders o
                LEFT JOIN order_items oi ON oi.order_id = o.id
                GROUP BY o.id ORDER BY o.created_at DESC
            """)
            orders = cur.fetchall()
    finally:
        db.close()
    for o in orders:
        o['subtotal']    = float(o['subtotal'])
        o['deposit_sum'] = float(o['deposit_sum'])
        o['start_date']  = str(o['start_date'])
        o['end_date']    = str(o['end_date'])
        o['created_at']  = str(o['created_at'])
    return jsonify(orders)

@app.route('/api/admin/orders/<int:order_id>/status', methods=['PATCH'])
@admin_required
def update_order_status(order_id):
    data   = request.get_json()
    status = data.get('status')
    if status not in ('new', 'processing', 'completed'):
        return jsonify({'error': 'Неверный статус'}), 400
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("UPDATE orders SET status=%s WHERE id=%s", (status, order_id))
        db.commit()
    except Exception:
        db.rollback()
        return jsonify({'error': 'Ошибка обновления'}), 500
    finally:
        db.close()
    return jsonify({'success': True})

@app.route('/api/admin/products')
@admin_required
def admin_products():
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT * FROM products ORDER BY id")
            products = cur.fetchall()
    finally:
        db.close()
    for p in products:
        p['price']    = float(p['price'])
        p['deposit']  = float(p['deposit'])
        p['in_stock'] = bool(p['in_stock'])
        p['image_url'] = p.get('image_url') or ''
    return jsonify(products)

@app.route('/api/admin/products/<int:product_id>/stock', methods=['PATCH'])
@admin_required
def toggle_stock(product_id):
    data     = request.get_json()
    in_stock = 1 if data.get('inStock') else 0
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("UPDATE products SET in_stock=%s WHERE id=%s", (in_stock, product_id))
            cur.execute("SELECT name FROM products WHERE id=%s", (product_id,))
            row = cur.fetchone()
        db.commit()
    except Exception:
        db.rollback()
        return jsonify({'error': 'Ошибка'}), 500
    finally:
        db.close()
    if not row:
        return jsonify({'error': 'Товар не найден'}), 404
    return jsonify({'success': True, 'name': row['name']})

# ─── API: Сообщения (admin) ──────────────────────────────────────────────────
@app.route('/api/admin/messages')
@admin_required
def admin_messages():
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT * FROM messages ORDER BY created_at DESC")
            msgs = cur.fetchall()
            # Помечаем все как прочитанные
            cur.execute("UPDATE messages SET is_read=1 WHERE is_read=0")
        db.commit()
    finally:
        db.close()
    for m in msgs:
        m['created_at'] = str(m['created_at'])
    return jsonify(msgs)

# ─── API: Загрузка фото товара ───────────────────────────────────────────────
@app.route('/api/admin/products/<int:product_id>/photo', methods=['POST'])
@admin_required
def upload_product_photo(product_id):
    if 'photo' not in request.files:
        return jsonify({'error': 'Файл не выбран'}), 400
    file = request.files['photo']
    if file.filename == '':
        return jsonify({'error': 'Файл не выбран'}), 400
    if not allowed_file(file.filename):
        return jsonify({'error': 'Допустимые форматы: jpg, jpeg, png, webp, gif'}), 400

    ext = file.filename.rsplit('.', 1)[1].lower()
    filename = f'product_{product_id}.{ext}'
    # Удаляем старые фото этого товара (другое расширение)
    for old_ext in ALLOWED_EXTENSIONS:
        old_path = os.path.join(app.config['UPLOAD_FOLDER'], f'product_{product_id}.{old_ext}')
        if os.path.exists(old_path) and old_ext != ext:
            os.remove(old_path)

    save_path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(filename))
    file.save(save_path)

    image_url = f'/static/uploads/products/{filename}'

    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("UPDATE products SET image_url=%s WHERE id=%s", (image_url, product_id))
            cur.execute("SELECT name FROM products WHERE id=%s", (product_id,))
            row = cur.fetchone()
        db.commit()
    except Exception:
        db.rollback()
        return jsonify({'error': 'Ошибка сохранения в БД'}), 500
    finally:
        db.close()

    if not row:
        return jsonify({'error': 'Товар не найден'}), 404
    return jsonify({'success': True, 'imageUrl': image_url, 'name': row['name']})


# ─── API: Удаление фото товара ───────────────────────────────────────────────
@app.route('/api/admin/products/<int:product_id>/photo', methods=['DELETE'])
@admin_required
def delete_product_photo(product_id):
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT image_url FROM products WHERE id=%s", (product_id,))
            row = cur.fetchone()
        if row and row['image_url']:
            # Удаляем файл с диска
            disk_path = os.path.join(os.path.dirname(__file__), row['image_url'].lstrip('/'))
            if os.path.exists(disk_path):
                os.remove(disk_path)
        with db.cursor() as cur:
            cur.execute("UPDATE products SET image_url=NULL WHERE id=%s", (product_id,))
        db.commit()
    except Exception:
        db.rollback()
        return jsonify({'error': 'Ошибка'}), 500
    finally:
        db.close()
    return jsonify({'success': True})


# ─── Запуск ──────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print("=" * 50)
    print("  KazanLens — аренда фото-видео техники")
    print(f"  Flask + MySQL  →  http://0.0.0.0:{port}")
    print("=" * 50)
    app.run(debug=False, host='0.0.0.0', port=port)
