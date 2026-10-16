-- Kategori Tablosu
CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    description TEXT
);

-- Ürün Tablosu
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    category_id INT REFERENCES categories(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    is_available BOOLEAN DEFAULT TRUE
);

-- Sipariş Yaşam Döngüsü Enum Türü (Pending -> Preparing -> Ready -> Completed)
DO $$ BEGIN
    CREATE TYPE order_status AS ENUM ('PENDING', 'PREPARING', 'READY', 'COMPLETED', 'CANCELLED');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Siparişler Tablosu
CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    customer_name VARCHAR(100) NOT NULL,
    status order_status DEFAULT 'PENDING',
    total_amount DECIMAL(10,2) DEFAULT 0.00,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Sipariş Detay Kalemleri
CREATE TABLE IF NOT EXISTS order_items (
    id SERIAL PRIMARY KEY,
    order_id INT REFERENCES orders(id) ON DELETE CASCADE,
    product_id INT REFERENCES products(id),
    quantity INT NOT NULL DEFAULT 1,
    unit_price DECIMAL(10,2) NOT NULL
);

-- Başlangıç Verileri (Varsayılan Kahve Menüsü)
INSERT INTO categories (name, description) VALUES 
('Sıcak Kahveler', 'Taze çekilmiş espresso bazlı sıcak içecekler'),
('Soğuk Kahveler', 'Buzlu ve serinletici özel kahve karışımları')
ON CONFLICT DO NOTHING;

INSERT INTO products (category_id, name, price) VALUES 
(1, 'Espresso', 60.00),
(1, 'Americano', 75.00),
(1, 'Caffe Latte', 90.00),
(1, 'Cappuccino', 90.00),
(2, 'Iced Latte', 95.00),
(2, 'Iced Americano', 80.00),
(2, 'Cold Brew', 100.00)
ON CONFLICT DO NOTHING;
