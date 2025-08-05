-- Demo SQL Queries for SQLite Viewer
-- Copy and paste these into the SQL Query tab to test advanced features

-- 1. Customer Analysis
-- Find active customers from specific cities
SELECT first_name, last_name, email, city, registration_date
FROM customers 
WHERE is_active = 1 AND city IN ('New York', 'Los Angeles', 'Chicago')
ORDER BY registration_date DESC;

-- 2. Sales Analysis
-- Top 10 customers by total order value
SELECT 
    c.first_name || ' ' || c.last_name as customer_name,
    c.email,
    COUNT(o.order_id) as total_orders,
    SUM(o.total_amount) as total_spent,
    AVG(o.total_amount) as avg_order_value
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.first_name, c.last_name, c.email
ORDER BY total_spent DESC
LIMIT 10;

-- 3. Product Performance
-- Products with low stock that need reordering
SELECT 
    product_name,
    category,
    price,
    stock_quantity,
    (SELECT COUNT(*) FROM orders WHERE product_id = p.product_id) as times_ordered
FROM products p
WHERE stock_quantity < 10
ORDER BY times_ordered DESC;

-- 4. Monthly Sales Trend
-- Sales by month for the current year
SELECT 
    strftime('%Y-%m', order_date) as month,
    COUNT(*) as total_orders,
    SUM(total_amount) as total_revenue,
    AVG(total_amount) as avg_order_value
FROM orders
WHERE strftime('%Y', order_date) = strftime('%Y', 'now')
GROUP BY strftime('%Y-%m', order_date)
ORDER BY month;

-- 5. Category Analysis
-- Revenue by product category
SELECT 
    p.category,
    COUNT(DISTINCT p.product_id) as products_count,
    COUNT(o.order_id) as total_orders,
    SUM(o.total_amount) as total_revenue,
    AVG(p.price) as avg_product_price
FROM products p
LEFT JOIN orders o ON p.product_id = o.product_id
GROUP BY p.category
ORDER BY total_revenue DESC;

-- 6. Customer Segmentation
-- Segment customers by order frequency
SELECT 
    CASE 
        WHEN order_count >= 10 THEN 'High Frequency'
        WHEN order_count >= 5 THEN 'Medium Frequency'
        WHEN order_count >= 1 THEN 'Low Frequency'
        ELSE 'No Orders'
    END as customer_segment,
    COUNT(*) as customer_count,
    AVG(total_spent) as avg_spent_per_customer
FROM (
    SELECT 
        c.customer_id,
        c.first_name,
        c.last_name,
        COUNT(o.order_id) as order_count,
        COALESCE(SUM(o.total_amount), 0) as total_spent
    FROM customers c
    LEFT JOIN orders o ON c.customer_id = o.customer_id
    GROUP BY c.customer_id, c.first_name, c.last_name
) customer_stats
GROUP BY customer_segment
ORDER BY avg_spent_per_customer DESC;

-- 7. Employee Analysis
-- Department salary statistics
SELECT 
    department,
    COUNT(*) as employee_count,
    AVG(salary) as avg_salary,
    MIN(salary) as min_salary,
    MAX(salary) as max_salary,
    SUM(salary) as total_payroll
FROM employees
GROUP BY department
ORDER BY avg_salary DESC;

-- 8. Recent Activity
-- Recent orders with customer and product details
SELECT 
    o.order_date,
    c.first_name || ' ' || c.last_name as customer_name,
    p.product_name,
    p.category,
    o.quantity,
    o.total_amount,
    o.status
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
ORDER BY o.order_date DESC
LIMIT 20;

-- 9. Data Quality Check
-- Find potential data quality issues
SELECT 'Customers with missing email' as issue, COUNT(*) as count
FROM customers WHERE email IS NULL OR email = ''
UNION ALL
SELECT 'Products with zero price' as issue, COUNT(*) as count
FROM products WHERE price <= 0
UNION ALL
SELECT 'Orders with zero quantity' as issue, COUNT(*) as count
FROM orders WHERE quantity <= 0
UNION ALL
SELECT 'Employees with future hire date' as issue, COUNT(*) as count
FROM employees WHERE hire_date > date('now');

-- 10. Complex Join Query
-- Customer lifetime value with product preferences
SELECT 
    c.customer_id,
    c.first_name || ' ' || c.last_name as customer_name,
    c.city,
    COUNT(DISTINCT o.order_id) as total_orders,
    COUNT(DISTINCT o.product_id) as unique_products_bought,
    SUM(o.total_amount) as lifetime_value,
    GROUP_CONCAT(DISTINCT p.category) as preferred_categories,
    MAX(o.order_date) as last_order_date
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN products p ON o.product_id = p.product_id
WHERE c.is_active = 1
GROUP BY c.customer_id, c.first_name, c.last_name, c.city
HAVING total_orders >= 3
ORDER BY lifetime_value DESC;