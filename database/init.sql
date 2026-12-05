CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    description TEXT,
    CONSTRAINT categories_name_unique UNIQUE (name)
);

CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    category_id INT REFERENCES categories(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    is_available BOOLEAN DEFAULT TRUE,
    CONSTRAINT products_category_name_unique UNIQUE (category_id, name)
);

DO $$ BEGIN
    CREATE TYPE order_status AS ENUM ('PENDING', 'PREPARING', 'READY', 'COMPLETED', 'CANCELLED');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    customer_name VARCHAR(100) NOT NULL,
    status order_status DEFAULT 'PENDING',
    total_amount DECIMAL(10,2) DEFAULT 0.00,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS order_items (
    id SERIAL PRIMARY KEY,
    order_id INT REFERENCES orders(id) ON DELETE CASCADE,
    product_id INT REFERENCES products(id),
    quantity INT NOT NULL DEFAULT 1,
    unit_price DECIMAL(10,2) NOT NULL
);

INSERT INTO categories (name, description) VALUES 
('Sıcak Kahveler', 'Taze çekilmiş espresso bazlı sıcak içecekler'),
('Soğuk Kahveler', 'Buzlu ve serinletici özel kahve karışımları'),
('Sıcak İçecekler', 'Kahve dışı sıcak içecekler ve çaylar'),
('Soğuk İçecekler', 'Kahve dışı soğuk içecekler')
ON CONFLICT (name) DO NOTHING;

INSERT INTO products (category_id, name, price) VALUES 
(1, 'Espresso', 60.00),
(1, 'Americano', 75.00),
(1, 'Caffe Latte', 90.00),
(1, 'Cappuccino', 90.00),
(2, 'Iced Latte', 95.00),
(2, 'Iced Americano', 80.00),
(2, 'Cold Brew', 100.00)
ON CONFLICT (category_id, name) DO NOTHING;

INSERT INTO products (category_id, name, price)
SELECT c.id, p.name, p.price
FROM (VALUES
    ('Sıcak İçecekler', 'Sıcak Çikolata', 85.00::DECIMAL(10,2)),
    ('Sıcak İçecekler', 'Chai Tea Latte', 90.00::DECIMAL(10,2)),
    ('Sıcak İçecekler', 'Matcha Latte', 95.00::DECIMAL(10,2)),
    ('Sıcak İçecekler', 'Bitki Çayı (Ihlamur / Adaçayı)', 65.00::DECIMAL(10,2)),
    ('Soğuk İçecekler', 'Ev Yapımı Limonata', 75.00::DECIMAL(10,2)),
    ('Soğuk İçecekler', 'Hibiscus Cool Lime', 85.00::DECIMAL(10,2)),
    ('Soğuk İçecekler', 'Ice Matcha Latte', 100.00::DECIMAL(10,2)),
    ('Soğuk İçecekler', 'Şeftalili Soğuk Çay', 70.00::DECIMAL(10,2))
) AS p(category_name, name, price)
JOIN categories c ON c.name = p.category_name
ON CONFLICT (category_id, name) DO NOTHING;

WITH demo_orders(customer_name, status, total_amount, created_at) AS (
    VALUES
        ('Elif Güngören', 'COMPLETED'::order_status, 180.00, TIMESTAMPTZ '2026-11-10 09:15:00+03'),
        ('Ahmet Yılmaz', 'COMPLETED'::order_status, 135.00, TIMESTAMPTZ '2026-11-14 11:30:00+03'),
        ('Zeynep Kaya', 'COMPLETED'::order_status, 180.00, TIMESTAMPTZ '2026-11-20 14:00:00+03'),
        ('Mert Demir', 'COMPLETED'::order_status, 155.00, TIMESTAMPTZ '2026-11-25 12:00:00+03'),
        ('Selin Arslan', 'COMPLETED'::order_status, 190.00, TIMESTAMPTZ '2026-12-01 16:45:00+03'),
        ('Ahmet Yılmaz', 'PREPARING'::order_status, 120.00, CURRENT_TIMESTAMP - INTERVAL '12 minutes'),
        ('Zeynep Kaya', 'PREPARING'::order_status, 170.00, CURRENT_TIMESTAMP - INTERVAL '8 minutes'),
        ('Mert Demir', 'READY'::order_status, 180.00, CURRENT_TIMESTAMP - INTERVAL '5 minutes'),
        ('Selin Arslan', 'PENDING'::order_status, 165.00, CURRENT_TIMESTAMP - INTERVAL '3 minutes'),
        ('Elif Güngören', 'PENDING'::order_status, 90.00, CURRENT_TIMESTAMP - INTERVAL '1 minute')
), inserted_orders AS (
    INSERT INTO orders (customer_name, status, total_amount, created_at, updated_at)
    SELECT customer_name, status, total_amount, created_at, created_at
    FROM demo_orders
    RETURNING id, customer_name, created_at
), demo_items(customer_name, created_at, product_name, quantity, unit_price) AS (
    VALUES
        ('Elif Güngören', TIMESTAMPTZ '2026-11-10 09:15:00+03', 'Caffe Latte', 2, 90.00),
        ('Ahmet Yılmaz', TIMESTAMPTZ '2026-11-14 11:30:00+03', 'Americano', 1, 75.00),
        ('Ahmet Yılmaz', TIMESTAMPTZ '2026-11-14 11:30:00+03', 'Espresso', 1, 60.00),
        ('Zeynep Kaya', TIMESTAMPTZ '2026-11-20 14:00:00+03', 'Sıcak Çikolata', 1, 85.00),
        ('Zeynep Kaya', TIMESTAMPTZ '2026-11-20 14:00:00+03', 'Matcha Latte', 1, 95.00),
        ('Mert Demir', TIMESTAMPTZ '2026-11-25 12:00:00+03', 'Ev Yapımı Limonata', 1, 75.00),
        ('Mert Demir', TIMESTAMPTZ '2026-11-25 12:00:00+03', 'Iced Americano', 1, 80.00),
        ('Selin Arslan', TIMESTAMPTZ '2026-12-01 16:45:00+03', 'Chai Tea Latte', 1, 90.00),
        ('Selin Arslan', TIMESTAMPTZ '2026-12-01 16:45:00+03', 'Cold Brew', 1, 100.00),
        ('Ahmet Yılmaz', CURRENT_TIMESTAMP - INTERVAL '12 minutes', 'Espresso', 2, 60.00),
        ('Zeynep Kaya', CURRENT_TIMESTAMP - INTERVAL '8 minutes', 'Iced Latte', 1, 95.00),
        ('Zeynep Kaya', CURRENT_TIMESTAMP - INTERVAL '8 minutes', 'Ev Yapımı Limonata', 1, 75.00),
        ('Mert Demir', CURRENT_TIMESTAMP - INTERVAL '5 minutes', 'Matcha Latte', 1, 95.00),
        ('Mert Demir', CURRENT_TIMESTAMP - INTERVAL '5 minutes', 'Sıcak Çikolata', 1, 85.00),
        ('Selin Arslan', CURRENT_TIMESTAMP - INTERVAL '3 minutes', 'Cold Brew', 1, 100.00),
        ('Selin Arslan', CURRENT_TIMESTAMP - INTERVAL '3 minutes', 'Bitki Çayı (Ihlamur / Adaçayı)', 1, 65.00),
        ('Elif Güngören', CURRENT_TIMESTAMP - INTERVAL '1 minute', 'Caffe Latte', 1, 90.00)
)
INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT o.id, p.id, i.quantity, i.unit_price
FROM demo_items i
JOIN inserted_orders o USING (customer_name, created_at)
JOIN products p ON p.name = i.product_name;
