"""
Скрипт инициализации базы данных KazanLens.
Запустить один раз: python init_db.py
На Railway: railway run python init_db.py
"""

import pymysql
import pymysql.cursors
from werkzeug.security import generate_password_hash
import os

def _env(key1, key2, default=''):
    return os.environ.get(key1) or os.environ.get(key2) or default

DB_CONFIG = {
    'host':        _env('MYSQL_HOST',     'MYSQLHOST',     'localhost'),
    'port':    int(_env('MYSQL_PORT',     'MYSQLPORT',     '3306')),
    'user':        _env('MYSQL_USER',     'MYSQLUSER',     'root'),
    'password':    _env('MYSQL_PASSWORD', 'MYSQLPASSWORD', '123456789'),
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit': False,
}

DB_NAME = _env('MYSQL_DATABASE', 'MYSQLDATABASE', 'kazanlens')

SQL_USERS = """
CREATE TABLE IF NOT EXISTS users (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100)  NOT NULL,
    email       VARCHAR(150)  NOT NULL UNIQUE,
    password    VARCHAR(255)  NOT NULL,
    phone       VARCHAR(20),
    role        ENUM('admin','user') DEFAULT 'user',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

SQL_PRODUCTS = """
CREATE TABLE IF NOT EXISTS products (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(200)  NOT NULL,
    category     VARCHAR(50)   NOT NULL,
    price        DECIMAL(10,2) NOT NULL,
    deposit      DECIMAL(10,2) NOT NULL,
    description  TEXT,
    image_emoji  VARCHAR(10)   DEFAULT '📷',
    image_url    VARCHAR(500)  DEFAULT NULL,
    in_stock     TINYINT(1)    DEFAULT 1,
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

SQL_ORDERS = """
CREATE TABLE IF NOT EXISTS orders (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    order_number  VARCHAR(30)   NOT NULL UNIQUE,
    user_id       INT           NULL,
    user_name     VARCHAR(100)  NOT NULL,
    user_phone    VARCHAR(20)   NOT NULL,
    user_email    VARCHAR(150)  NOT NULL,
    start_date    DATE          NOT NULL,
    end_date      DATE          NOT NULL,
    subtotal      DECIMAL(10,2) NOT NULL,
    deposit_sum   DECIMAL(10,2) NOT NULL DEFAULT 0,
    comment       TEXT,
    status        ENUM('new','processing','completed') DEFAULT 'new',
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

SQL_ORDER_ITEMS = """
CREATE TABLE IF NOT EXISTS order_items (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    order_id      INT           NOT NULL,
    product_id    INT           NULL,
    product_name  VARCHAR(200)  NOT NULL,
    quantity      INT           NOT NULL DEFAULT 1,
    price         DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (order_id)   REFERENCES orders(id)   ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

# ИСПРАВЛЕНО: добавлена таблица для хранения сообщений с формы контактов
SQL_MESSAGES = """
CREATE TABLE IF NOT EXISTS messages (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(100) NOT NULL,
    phone      VARCHAR(20)  NOT NULL,
    message    TEXT         NOT NULL,
    is_read    TINYINT(1)   DEFAULT 0,
    created_at DATETIME     DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

PRODUCTS = [
    (1,  'Sony A7 IV',             'camera',     2500, 15000, '33 МП, 4K 60p, автофокус AI',          '📷'),
    (2,  'Canon EOS R6',           'camera',     2200, 12000, '20 МП, 4K 60p, IBIS стабилизация',     '📷'),
    (3,  'Nikon Z8',               'camera',     4200, 24000, '45.7 МП, 8K видео, флагман',           '📷'),
    (4,  'Sigma 24-70mm f/2.8',    'lens',       1200,  8000, 'Светосильный зум, высокая резкость',   '🔍'),
    (5,  'Sony 70-200mm f/2.8 GM', 'lens',       1800, 12000, 'Телезум премиум-класса',               '🔍'),
    (6,  'Canon 50mm f/1.2 L',     'lens',       1600, 10000, 'Портретник с потрясающим боке',        '🔍'),
    (7,  'DJI RS 3 Pro',           'stabilizer', 1800, 10000, 'Профессиональный стабилизатор',        '⚙️'),
    (8,  'Zhiyun Weebill 3',       'stabilizer', 1400,  8000, 'Легкий, с подсветкой',               '⚙️'),
    (9,  'Godox SL60W',            'light',       800,  5000, 'LED 60W с COB лампой',                 '💡'),
    (10, 'Aputure 120d II',        'light',      2000, 12000, '120W, высокая цветопередача',           '💡'),
    (11, 'Rode Wireless GO II',    'audio',       900,  5000, 'Радиосистема с 2 передатчиками',       '🎤'),
    (12, 'DJI Mini 4 Pro',         'drone',      3000, 20000, '4K, обход препятствий',                '🚁'),
]

def init():
    print("🔧 Инициализация базы данных KazanLens...")
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            cur.execute(f"USE `{DB_NAME}`")
            cur.execute(SQL_USERS)
            cur.execute(SQL_PRODUCTS)
            cur.execute(SQL_ORDERS)
            cur.execute(SQL_ORDER_ITEMS)
            cur.execute(SQL_MESSAGES)
            conn.commit()
            print("✅ Таблицы созданы")

            cur.execute("SELECT COUNT(*) AS c FROM users")
            if cur.fetchone()['c'] == 0:
                # ИСПРАВЛЕНО: хэши генерируются здесь, а не хранятся как заглушки в SQL
                admin_hash = generate_password_hash('admin123')
                user_hash  = generate_password_hash('user123')
                cur.execute(
                    "INSERT INTO users (name,email,password,phone,role) VALUES (%s,%s,%s,%s,%s)",
                    ('Администратор', 'admin@kazanlens.ru', admin_hash, '+7(843)200-00-01', 'admin')
                )
                cur.execute(
                    "INSERT INTO users (name,email,password,phone,role) VALUES (%s,%s,%s,%s,%s)",
                    ('Арслан Каримов', 'arslan@mail.ru', user_hash, '+7(843)200-00-02', 'user')
                )
                conn.commit()
                print("✅ Тестовые пользователи добавлены")
                print("   👑 admin@kazanlens.ru / admin123")
                print("   👤 arslan@mail.ru     / user123")
            else:
                print("ℹ️  Пользователи уже существуют")

            cur.execute("SELECT COUNT(*) AS c FROM products")
            if cur.fetchone()['c'] == 0:
                for p in PRODUCTS:
                    cur.execute(
                        "INSERT INTO products (id,name,category,price,deposit,description,image_emoji) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        p
                    )
                conn.commit()
                print(f"✅ Добавлено {len(PRODUCTS)} товаров в каталог")
            else:
                print("ℹ️  Товары уже существуют")

    finally:
        conn.close()

    print("\n🚀 Готово! Запускайте: python app.py")

if __name__ == '__main__':
    init()
