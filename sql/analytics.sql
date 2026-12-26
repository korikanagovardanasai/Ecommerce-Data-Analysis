-- Analytical Queries

-- Total revenue
SELECT SUM(payment_value) as total_revenue
FROM payments;

-- Monthly revenue trend
SELECT 
    SUBSTR(order_purchase_timestamp, 1, 7) as month,
    SUM(p.payment_value) as revenue
FROM orders o
JOIN payments p ON o.order_id = p.order_id
GROUP BY month
ORDER BY month;

-- Orders per month
SELECT 
    SUBSTR(order_purchase_timestamp, 1, 7) as month,
    COUNT(DISTINCT order_id) as total_orders
FROM orders
GROUP BY month
ORDER BY month;

-- Top 10 product categories by revenue
SELECT 
    pc.category_name_english as category,
    SUM(oi.price) as revenue
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
JOIN product_categories pc ON p.product_category_name = pc.category_name
GROUP BY category
ORDER BY revenue DESC
LIMIT 10;

-- Top 10 products by revenue
SELECT 
    oi.product_id,
    pc.category_name_english as category,
    SUM(oi.price) as revenue
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
LEFT JOIN product_categories pc ON p.product_category_name = pc.category_name
GROUP BY oi.product_id, category
ORDER BY revenue DESC
LIMIT 10;

-- Average order value
SELECT 
    AVG(order_total) as average_order_value
FROM (
    SELECT order_id, SUM(payment_value) as order_total
    FROM payments
    GROUP BY order_id
);

-- Customers by state
SELECT 
    customer_state,
    COUNT(DISTINCT customer_unique_id) as total_customers
FROM customers
GROUP BY customer_state
ORDER BY total_customers DESC;

-- Payment method distribution
SELECT 
    payment_type,
    COUNT(*) as transaction_count,
    SUM(payment_value) as total_value
FROM payments
GROUP BY payment_type
ORDER BY transaction_count DESC;

-- Review score distribution
SELECT 
    review_score,
    COUNT(*) as count
FROM reviews
GROUP BY review_score
ORDER BY review_score DESC;

-- Order status distribution
SELECT 
    order_status,
    COUNT(*) as total_orders
FROM orders
GROUP BY order_status
ORDER BY total_orders DESC;

-- Repeat customer rate
SELECT 
    CAST(SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) AS REAL) / COUNT(*) as repeat_rate
FROM (
    SELECT c.customer_unique_id, COUNT(o.order_id) as order_count
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
);

-- Average delivery time by state
SELECT 
    c.customer_state,
    AVG(JULIANDAY(o.order_delivered_customer_date) - JULIANDAY(o.order_purchase_timestamp)) as avg_delivery_days
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_delivered_customer_date IS NOT NULL
GROUP BY c.customer_state
ORDER BY avg_delivery_days;

-- Customer spending distribution
SELECT 
    CASE 
        WHEN spending < 50 THEN 'Under 50'
        WHEN spending < 100 THEN '50-100'
        WHEN spending < 200 THEN '100-200'
        WHEN spending < 500 THEN '200-500'
        ELSE 'Over 500'
    END as spending_tier,
    COUNT(*) as customer_count
FROM (
    SELECT c.customer_unique_id, SUM(p.payment_value) as spending
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN payments p ON o.order_id = p.order_id
    GROUP BY c.customer_unique_id
)
GROUP BY spending_tier;
