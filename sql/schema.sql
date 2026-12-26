-- E-Commerce AI Platform Database Schema
-- Compatible with PostgreSQL and SQLite

-- Drop tables if exist (in reverse dependency order)
DROP TABLE IF EXISTS recommendations;
DROP TABLE IF EXISTS customer_predictions;
DROP TABLE IF EXISTS customer_segments;
DROP TABLE IF EXISTS customer_features;
DROP TABLE IF EXISTS product_similarity;
DROP TABLE IF EXISTS product_popularity;
DROP TABLE IF EXISTS review_sentiments;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS product_categories;
DROP TABLE IF EXISTS sellers;
DROP TABLE IF EXISTS geolocation;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS model_metadata;

-- Customers
CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    customer_unique_id TEXT NOT NULL,
    customer_zip_code_prefix TEXT,
    customer_city TEXT,
    customer_state TEXT
);
CREATE INDEX idx_customers_unique_id ON customers(customer_unique_id);
CREATE INDEX idx_customers_state ON customers(customer_state);

-- Product Categories
CREATE TABLE product_categories (
    category_name TEXT PRIMARY KEY,
    category_name_english TEXT
);

-- Products
CREATE TABLE products (
    product_id TEXT PRIMARY KEY,
    product_category_name TEXT,
    product_name_length INTEGER,
    product_description_length INTEGER,
    product_photos_qty INTEGER,
    product_weight_g REAL,
    product_length_cm REAL,
    product_height_cm REAL,
    product_width_cm REAL,
    FOREIGN KEY (product_category_name) REFERENCES product_categories(category_name)
);
CREATE INDEX idx_products_category ON products(product_category_name);

-- Sellers
CREATE TABLE sellers (
    seller_id TEXT PRIMARY KEY,
    seller_zip_code_prefix TEXT,
    seller_city TEXT,
    seller_state TEXT
);

-- Orders
CREATE TABLE orders (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    order_status TEXT,
    order_purchase_timestamp TEXT,
    order_approved_at TEXT,
    order_delivered_carrier_date TEXT,
    order_delivered_customer_date TEXT,
    order_estimated_delivery_date TEXT,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_orders_status ON orders(order_status);
CREATE INDEX idx_orders_purchase_date ON orders(order_purchase_timestamp);

-- Order Items
CREATE TABLE order_items (
    order_id TEXT NOT NULL,
    order_item_id INTEGER NOT NULL,
    product_id TEXT NOT NULL,
    seller_id TEXT NOT NULL,
    shipping_limit_date TEXT,
    price REAL NOT NULL,
    freight_value REAL,
    PRIMARY KEY (order_id, order_item_id),
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id),
    FOREIGN KEY (seller_id) REFERENCES sellers(seller_id)
);
CREATE INDEX idx_order_items_product ON order_items(product_id);
CREATE INDEX idx_order_items_seller ON order_items(seller_id);

-- Payments
CREATE TABLE payments (
    order_id TEXT NOT NULL,
    payment_sequential INTEGER NOT NULL,
    payment_type TEXT,
    payment_installments INTEGER,
    payment_value REAL,
    PRIMARY KEY (order_id, payment_sequential),
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);
CREATE INDEX idx_payments_type ON payments(payment_type);

-- Reviews
CREATE TABLE reviews (
    review_id TEXT NOT NULL,
    order_id TEXT NOT NULL,
    review_score INTEGER,
    review_comment_title TEXT,
    review_comment_message TEXT,
    review_creation_date TEXT,
    review_answer_timestamp TEXT,
    PRIMARY KEY (review_id, order_id),
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);
CREATE INDEX idx_reviews_score ON reviews(review_score);

-- Geolocation (sampled/deduplicated)
CREATE TABLE geolocation (
    geolocation_zip_code_prefix TEXT PRIMARY KEY,
    geolocation_lat REAL,
    geolocation_lng REAL,
    geolocation_city TEXT,
    geolocation_state TEXT
);

-- ========== ANALYTICAL TABLES ==========

-- Customer Features (one row per customer_unique_id)
CREATE TABLE customer_features (
    customer_unique_id TEXT PRIMARY KEY,
    recency INTEGER,
    frequency INTEGER,
    monetary REAL,
    average_order_value REAL,
    average_items_per_order REAL,
    average_freight_cost REAL,
    average_review_score REAL,
    preferred_product_category TEXT,
    preferred_payment_method TEXT,
    customer_state TEXT,
    customer_city TEXT,
    average_delivery_time REAL,
    cancelled_order_count INTEGER DEFAULT 0,
    total_items INTEGER,
    total_orders INTEGER,
    total_spending REAL,
    first_purchase_date TEXT,
    last_purchase_date TEXT,
    rfm_r_score INTEGER,
    rfm_f_score INTEGER,
    rfm_m_score INTEGER,
    rfm_score INTEGER,
    rfm_segment TEXT
);
CREATE INDEX idx_cf_state ON customer_features(customer_state);
CREATE INDEX idx_cf_segment ON customer_features(rfm_segment);

-- Customer Segments (ML clusters)
CREATE TABLE customer_segments (
    customer_unique_id TEXT PRIMARY KEY,
    segment_id INTEGER NOT NULL,
    segment_label TEXT,
    confidence REAL,
    FOREIGN KEY (customer_unique_id) REFERENCES customer_features(customer_unique_id)
);
CREATE INDEX idx_cs_segment ON customer_segments(segment_id);

-- Customer Predictions
CREATE TABLE customer_predictions (
    customer_unique_id TEXT PRIMARY KEY,
    will_return_probability REAL,
    will_return_prediction INTEGER,
    model_name TEXT,
    model_version TEXT,
    predicted_at TEXT,
    FOREIGN KEY (customer_unique_id) REFERENCES customer_features(customer_unique_id)
);

-- Product Popularity
CREATE TABLE product_popularity (
    product_id TEXT PRIMARY KEY,
    total_orders INTEGER,
    total_quantity INTEGER,
    total_revenue REAL,
    average_price REAL,
    average_review_score REAL,
    popularity_rank INTEGER,
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- Product Similarity (precomputed)
CREATE TABLE product_similarity (
    product_id_a TEXT NOT NULL,
    product_id_b TEXT NOT NULL,
    similarity_score REAL NOT NULL,
    PRIMARY KEY (product_id_a, product_id_b)
);
CREATE INDEX idx_ps_product_a ON product_similarity(product_id_a);

-- Recommendations (precomputed)
CREATE TABLE recommendations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_unique_id TEXT NOT NULL,
    product_id TEXT NOT NULL,
    score REAL,
    reason TEXT,
    rank INTEGER,
    strategy TEXT,
    FOREIGN KEY (customer_unique_id) REFERENCES customer_features(customer_unique_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);
CREATE INDEX idx_rec_customer ON recommendations(customer_unique_id);
CREATE INDEX idx_rec_rank ON recommendations(rank);

-- Review Sentiments (NLP)
CREATE TABLE review_sentiments (
    review_id TEXT PRIMARY KEY,
    order_id TEXT,
    sentiment TEXT,
    sentiment_score REAL,
    cleaned_text TEXT
);

-- Model Metadata
CREATE TABLE model_metadata (
    model_name TEXT PRIMARY KEY,
    model_version TEXT,
    trained_at TEXT,
    metrics TEXT,
    parameters TEXT,
    description TEXT
);
