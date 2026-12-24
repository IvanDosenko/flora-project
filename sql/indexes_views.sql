SET client_encoding = 'UTF8';

CREATE INDEX idx_products_category ON products(category);
CREATE INDEX idx_products_name_lower ON products(LOWER(name));
CREATE INDEX idx_orders_user_id ON orders(user_id);
CREATE INDEX idx_orders_order_date ON orders(order_date);
CREATE INDEX idx_order_items_order_id ON order_items(order_id);

CREATE OR REPLACE VIEW v_product_discount AS
SELECT
    p.product_id,
    p.name,
    p.base_price,
    CASE
        WHEN NOT EXISTS (
            SELECT 1
            FROM order_items oi
            JOIN orders o ON o.order_id = oi.order_id
            JOIN variants v ON v.variant_id = oi.variant_id
            WHERE v.product_id = p.product_id
              AND o.order_date >= DATE_TRUNC('month', CURRENT_DATE - INTERVAL '1 month')
              AND o.order_date <  DATE_TRUNC('month', CURRENT_DATE)
        )
        THEN ROUND(p.base_price * 0.75, 2)
        ELSE p.base_price
    END AS effective_price
FROM products p;

CREATE OR REPLACE VIEW v_product_stock AS
SELECT
    p.product_id,
    p.name,
    COALESCE(SUM(si.quantity), 0) AS total_quantity
FROM products p
LEFT JOIN variants v ON v.product_id = p.product_id
LEFT JOIN stock_items si ON si.variant_id = v.variant_id
GROUP BY p.product_id, p.name;

GRANT SELECT ON v_product_discount, v_product_stock TO flora_app, flora_readonly;