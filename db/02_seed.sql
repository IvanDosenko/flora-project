SET client_encoding = 'UTF8';
-- Включаем pgcrypto, чтобы генерировать bcrypt-хеши паролей средствами PostgreSQL
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. Роли
INSERT INTO roles (role_name) VALUES
    ('admin'),
    ('manager'),
    ('user');

-- 2. Пользователи (пароли: admin123, manager123, client123)
INSERT INTO users (full_name, login, password_hash, role_id) VALUES
    ('Иванов Иван Иванович', 'admin', crypt('admin123', gen_salt('bf', 10)), 1),
    ('Петрова Мария Сергеевна', 'manager', crypt('manager123', gen_salt('bf', 10)), 2),
    ('Сидоров Алексей Петрович', 'client', crypt('client123', gen_salt('bf', 10)), 3);

-- 3. Товары (разные категории по ТЗ)
INSERT INTO products (name, category, supplier, composition, base_price, image_path) VALUES
    ('Розы красные (срезка)', 'срезка', 'Питомник «Роза»', 'Роза 60 см, 25 шт.', 1000.00, NULL),
    ('Букет «Весенний»', 'монобукет', 'Цветочный двор', 'Тюльпаны 15 шт., гипсофила', 1500.00, NULL),
    ('Авторский букет «Закат»', 'авторский букет', 'Флора-Студия', 'Пионы, эустома, зелень', 2800.00, NULL),
    ('Композиция в шляпной коробке', 'композиция', 'Цветочный двор', 'Розы, хризантемы, коробка', 2200.00, NULL),
    ('Орхидея Фаленопсис', 'горшечные', 'Флора-Питомник', 'Фаленопсис в керамическом горшке', 1200.00, NULL);

-- 4. Варианты (размеры S / M / L)
INSERT INTO variants (product_id, size_code, price_modifier) VALUES
    (1, 'S', 0), (1, 'M', 300), (1, 'L', 600),          -- variant_id 1, 2, 3
    (2, 'S', 0), (2, 'M', 400), (2, 'L', 800),          -- variant_id 4, 5, 6
    (3, 'M', 0), (3, 'L', 500),                         -- variant_id 7, 8
    (4, 'S', 0), (4, 'M', 350),                         -- variant_id 9, 10
    (5, 'S', 0);                                        -- variant_id 11

-- 5. Остатки на складе
-- Товары 4 и 5 получат суммарный остаток <= 3 (будут подсвечиваться красным)
INSERT INTO stock_items (variant_id, quantity) VALUES
    (1, 10), (2, 6), (3, 4),     -- товар 1: всего 20
    (4, 5), (5, 3), (6, 2),      -- товар 2: всего 10
    (7, 7), (8, 5),              -- товар 3: всего 12
    (9, 1), (10, 1),             -- товар 4: всего 2  (< 3)
    (11, 2);                     -- товар 5: всего 2  (< 3)

-- 6. Заказ за ПРЕДЫДУЩИЙ календарный месяц на товар 1 (чтобы у него НЕ было скидки 25%)
INSERT INTO orders (order_date, user_id, status) VALUES
    (DATE_TRUNC('month', CURRENT_DATE) - INTERVAL '5 days', 3, 'completed');

INSERT INTO order_items (order_id, variant_id, quantity, unit_price) VALUES
    (1, 1, 1, 1000.00);