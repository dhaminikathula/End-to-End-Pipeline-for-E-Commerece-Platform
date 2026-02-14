-- Query 1: Top 10 Products by Revenue
-- Identify best-selling products to optimize inventory and marketing.
SELECT 
    p.product_name,
    p.category,
    SUM(f.line_total) as total_revenue,
    SUM(f.quantity) as units_sold,
    AVG(f.unit_price) as avg_price
FROM warehouse.fact_sales f
JOIN warehouse.dim_products p ON f.product_key = p.product_key
GROUP BY p.product_name, p.category
ORDER BY total_revenue DESC
LIMIT 10;

-- Query 2: Monthly Sales Trend
-- Analyze revenue growth over time to identify seasonal patterns.
SELECT 
    d.year || '-' || LPAD(d.month::text, 2, '0') as year_month,
    SUM(f.line_total) as total_revenue,
    COUNT(DISTINCT f.transaction_id) as total_transactions,
    SUM(f.line_total) / COUNT(DISTINCT f.transaction_id) as average_order_value,
    COUNT(DISTINCT f.customer_key) as unique_customers
FROM warehouse.fact_sales f
JOIN warehouse.dim_date d ON f.date_key = d.date_key
GROUP BY year_month
ORDER BY year_month;

-- Query 3: Customer Segmentation Analysis
-- Group customers by lifetime spending to target high-value segments.
WITH customer_spending AS (
    SELECT 
        customer_key,
        SUM(line_total) as total_spent
    FROM warehouse.fact_sales
    GROUP BY customer_key
)
SELECT 
    CASE 
        WHEN total_spent < 1000 THEN '$0-$1,000'
        WHEN total_spent < 5000 THEN '$1,000-$5,000'
        WHEN total_spent < 10000 THEN '$5,000-$10,000'
        ELSE '$10,000+'
    END as spending_segment,
    COUNT(customer_key) as customer_count,
    SUM(total_spent) as total_revenue,
    AVG(total_spent) as avg_transaction_value
FROM customer_spending
GROUP BY 1
ORDER BY total_revenue DESC;

-- Query 4: Category Performance
-- Compare product categories to allocate resources effectively.
SELECT 
    p.category,
    SUM(f.line_total) as total_revenue,
    SUM(f.profit) as total_profit,
    (SUM(f.profit) / SUM(f.line_total)) * 100 as profit_margin_pct,
    SUM(f.quantity) as units_sold
FROM warehouse.fact_sales f
JOIN warehouse.dim_products p ON f.product_key = p.product_key
GROUP BY p.category
ORDER BY total_revenue DESC;

-- Query 5: Payment Method Distribution
-- Understand payment preferences to optimize checkout flow.
SELECT 
    pm.payment_method_name,
    COUNT(DISTINCT f.transaction_id) as transaction_count,
    SUM(f.line_total) as total_revenue,
    (COUNT(DISTINCT f.transaction_id)::decimal / (SELECT COUNT(DISTINCT transaction_id) FROM warehouse.fact_sales)) * 100 as pct_of_transactions,
    (SUM(f.line_total) / (SELECT SUM(line_total) FROM warehouse.fact_sales)) * 100 as pct_of_revenue
FROM warehouse.fact_sales f
JOIN warehouse.dim_payment_method pm ON f.payment_method_key = pm.payment_method_key
GROUP BY pm.payment_method_name
ORDER BY total_revenue DESC;

-- Query 6: Geographic Analysis
-- Identify high-revenue locations for regional marketing.
SELECT 
    c.state,
    SUM(f.line_total) as total_revenue,
    COUNT(DISTINCT f.customer_key) as total_customers,
    SUM(f.line_total) / COUNT(DISTINCT f.customer_key) as avg_revenue_per_customer
FROM warehouse.fact_sales f
JOIN warehouse.dim_customers c ON f.customer_key = c.customer_key
GROUP BY c.state
ORDER BY total_revenue DESC
LIMIT 10;

-- Query 7: Customer Lifetime Value (CLV)
-- Analyze customer value and tenure.
SELECT 
    c.customer_id,
    c.first_name || ' ' || c.last_name as full_name,
    SUM(f.line_total) as total_spent,
    COUNT(DISTINCT f.transaction_id) as transaction_count,
    CURRENT_DATE - c.effective_date as days_since_registration, -- Approximate tenure from effective date
    SUM(f.line_total) / COUNT(DISTINCT f.transaction_id) as avg_order_value
FROM warehouse.fact_sales f
JOIN warehouse.dim_customers c ON f.customer_key = c.customer_key
GROUP BY c.customer_id, full_name, c.effective_date
ORDER BY total_spent DESC
LIMIT 10;

-- Query 8: Product Profitability Analysis
-- Identify most profitable products.
SELECT 
    p.product_name,
    p.category,
    SUM(f.profit) as total_profit,
    (SUM(f.profit) / SUM(f.line_total)) * 100 as profit_margin,
    SUM(f.line_total) as revenue,
    SUM(f.quantity) as units_sold
FROM warehouse.fact_sales f
JOIN warehouse.dim_products p ON f.product_key = p.product_key
GROUP BY p.product_name, p.category
ORDER BY total_profit DESC
LIMIT 10;

-- Query 9: Day of Week Sales Pattern
-- Identify optimal times for promotions.
SELECT 
    d.day_name,
    AVG(daily_revenue) as avg_daily_revenue,
    AVG(daily_txns) as avg_daily_transactions,
    SUM(daily_revenue) as total_revenue
FROM (
    SELECT 
        date_key,
        SUM(line_total) as daily_revenue,
        COUNT(DISTINCT transaction_id) as daily_txns
    FROM warehouse.fact_sales
    GROUP BY date_key
) daily_stats
JOIN warehouse.dim_date d ON daily_stats.date_key = d.date_key
GROUP BY d.day_name
ORDER BY avg_daily_revenue DESC;

-- Query 10: Discount Impact Analysis
-- Analyze how discounts affect sales volume and revenue.
SELECT 
    CASE 
        WHEN (f.discount_amount / (f.unit_price * f.quantity)) * 100 = 0 THEN '0%'
        WHEN (f.discount_amount / (f.unit_price * f.quantity)) * 100 between 1 and 10 THEN '1-10%'
        WHEN (f.discount_amount / (f.unit_price * f.quantity)) * 100 between 11 and 25 THEN '11-25%'
        WHEN (f.discount_amount / (f.unit_price * f.quantity)) * 100 between 26 and 50 THEN '26-50%'
        ELSE '50%+'
    END as discount_range,
    AVG((f.discount_amount / (f.unit_price * f.quantity)) * 100) as avg_discount_pct,
    SUM(f.quantity) as total_quantity_sold,
    SUM(f.line_total) as total_revenue,
    AVG(f.line_total) as avg_line_total
FROM warehouse.fact_sales f
WHERE f.quantity > 0
GROUP BY 1
ORDER BY total_revenue DESC;
