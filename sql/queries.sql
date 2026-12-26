-- Utility Queries

-- Get customer profile with features
SELECT 
    c.customer_unique_id,
    c.customer_city,
    c.customer_state,
    cf.*,
    cs.segment_label,
    cp.will_return_probability
FROM customers c
JOIN customer_features cf ON c.customer_unique_id = cf.customer_unique_id
LEFT JOIN customer_segments cs ON c.customer_unique_id = cs.customer_unique_id
LEFT JOIN customer_predictions cp ON c.customer_unique_id = cp.customer_unique_id
WHERE c.customer_unique_id = :customer_unique_id
LIMIT 1;

-- Get customer orders with items
SELECT 
    o.order_id,
    o.order_status,
    o.order_purchase_timestamp,
    oi.product_id,
    oi.price,
    p.product_category_name
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
JOIN products p ON oi.product_id = p.product_id
WHERE c.customer_unique_id = :customer_unique_id
ORDER BY o.order_purchase_timestamp DESC;

-- Get product details with stats
SELECT 
    p.*,
    pc.category_name_english,
    pp.total_orders,
    pp.total_revenue,
    pp.average_review_score,
    pp.popularity_rank
FROM products p
LEFT JOIN product_categories pc ON p.product_category_name = pc.category_name
LEFT JOIN product_popularity pp ON p.product_id = pp.product_id
WHERE p.product_id = :product_id;

-- Get segment summary
SELECT 
    segment_label,
    COUNT(*) as num_customers,
    AVG(confidence) as avg_confidence
FROM customer_segments
GROUP BY segment_label;

-- Get recommendation for customer
SELECT 
    r.product_id,
    p.product_category_name,
    r.score,
    r.reason,
    r.strategy
FROM recommendations r
JOIN products p ON r.product_id = p.product_id
WHERE r.customer_unique_id = :customer_unique_id
ORDER BY r.rank ASC
LIMIT 10;
