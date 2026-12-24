-- Роли приложения
CREATE TABLE roles (
    role_id SERIAL PRIMARY KEY,
    role_name VARCHAR(50) NOT NULL UNIQUE
        CHECK (role_name IN ('admin', 'manager', 'user'))
);

-- Пользователи
CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    full_name VARCHAR(200) NOT NULL,
    login VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255),
    role_id INTEGER NOT NULL REFERENCES roles(role_id)
);

-- Товары
CREATE TABLE products (
    product_id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    category VARCHAR(100) NOT NULL,
    supplier VARCHAR(200),
    composition TEXT,
    base_price NUMERIC(10,2) NOT NULL CHECK (base_price >= 0),
    image_path VARCHAR(500),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Варианты (размеры)
CREATE TABLE variants (
    variant_id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
    size_code VARCHAR(10) NOT NULL,
    price_modifier NUMERIC(10,2) DEFAULT 0,
    UNIQUE (product_id, size_code)
);

-- Остатки
CREATE TABLE stock_items (
    stock_id SERIAL PRIMARY KEY,
    variant_id INTEGER NOT NULL REFERENCES variants(variant_id) ON DELETE CASCADE,
    quantity INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    UNIQUE (variant_id)
);

-- Заказы
CREATE TABLE orders (
    order_id SERIAL PRIMARY KEY,
    order_date TIMESTAMP NOT NULL DEFAULT NOW(),
    user_id INTEGER NOT NULL REFERENCES users(user_id),
    status VARCHAR(50) DEFAULT 'new'
);

-- Состав заказа
CREATE TABLE order_items (
    item_id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    variant_id INTEGER NOT NULL REFERENCES variants(variant_id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(10,2) NOT NULL CHECK (unit_price >= 0),
    line_total NUMERIC(10,2) GENERATED ALWAYS AS (quantity * unit_price) STORED
);