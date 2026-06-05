-- ============================================================
--  KazanLens — MySQL скрипт инициализации базы данных
--  Запустить: mysql -u root -p < database.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS kazanlens
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE kazanlens;

-- ──────────────────────────────────────────
--  Таблица пользователей
-- ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100)  NOT NULL,
    email       VARCHAR(150)  NOT NULL UNIQUE,
    password    VARCHAR(255)  NOT NULL,
    phone       VARCHAR(20),
    role        ENUM('admin','user') DEFAULT 'user',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ──────────────────────────────────────────
--  Таблица товаров
-- ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS products (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    name         VARCHAR(200)    NOT NULL,
    category     VARCHAR(50)     NOT NULL,
    price        DECIMAL(10,2)   NOT NULL,
    deposit      DECIMAL(10,2)   NOT NULL,
    description  TEXT,
    image_emoji  VARCHAR(10)     DEFAULT '📷',
    image_url    VARCHAR(500)    DEFAULT NULL,
    in_stock     TINYINT(1)      DEFAULT 1,
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ──────────────────────────────────────────
--  Таблица заказов
-- ──────────────────────────────────────────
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

-- ──────────────────────────────────────────
--  Таблица позиций заказа
-- ──────────────────────────────────────────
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

-- ──────────────────────────────────────────
--  Таблица сообщений (контактная форма)
--  ИСПРАВЛЕНО: раньше эта таблица отсутствовала,
--  данные из формы нигде не сохранялись
-- ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS messages (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(100) NOT NULL,
    phone      VARCHAR(20)  NOT NULL,
    message    TEXT         NOT NULL,
    is_read    TINYINT(1)   DEFAULT 0,
    created_at DATETIME     DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ──────────────────────────────────────────
--  Тестовые пользователи
--  ИСПРАВЛЕНО: хэши генерируются через init_db.py
--  Используйте: python init_db.py
--  admin@kazanlens.ru / admin123
--  arslan@mail.ru     / user123
-- ──────────────────────────────────────────

-- ──────────────────────────────────────────
--  Каталог оборудования
-- ──────────────────────────────────────────
INSERT IGNORE INTO products (id, name, category, price, deposit, description, image_emoji) VALUES
  (1,  'Sony A7 IV',              'camera',     2500, 15000, '33 МП, 4K 60p, автофокус AI',           '📷'),
  (2,  'Canon EOS R6',            'camera',     2200, 12000, '20 МП, 4K 60p, IBIS стабилизация',      '📷'),
  (3,  'Nikon Z8',                'camera',     4200, 24000, '45.7 МП, 8K видео, флагман',            '📷'),
  (4,  'Sigma 24-70mm f/2.8',     'lens',       1200,  8000, 'Светосильный зум, высокая резкость',    '🔍'),
  (5,  'Sony 70-200mm f/2.8 GM',  'lens',       1800, 12000, 'Телезум премиум-класса',                '🔍'),
  (6,  'Canon 50mm f/1.2 L',      'lens',       1600, 10000, 'Портретник с потрясающим боке',         '🔍'),
  (7,  'DJI RS 3 Pro',            'stabilizer', 1800, 10000, 'Профессиональный стабилизатор',         '⚙️'),
  (8,  'Zhiyun Weebill 3',        'stabilizer', 1400,  8000, 'Легкий, с подсветкой',                 '⚙️'),
  (9,  'Godox SL60W',             'light',       800,  5000, 'LED 60W с COB лампой',                  '💡'),
  (10, 'Aputure 120d II',         'light',      2000, 12000, '120W, высокая цветопередача',            '💡'),
  (11, 'Rode Wireless GO II',     'audio',       900,  5000, 'Радиосистема с 2 передатчиками',        '🎤'),
  (12, 'DJI Mini 4 Pro',          'drone',      3000, 20000, '4K, обход препятствий',                 '🚁');
