-- Миграция: добавить поддержку фото для товаров
-- Запустить если БД уже создана: mysql -u root -p kazanlens < migrate_add_photos.sql

USE kazanlens;

ALTER TABLE products
    ADD COLUMN IF NOT EXISTS image_url VARCHAR(500) DEFAULT NULL
    AFTER image_emoji;
