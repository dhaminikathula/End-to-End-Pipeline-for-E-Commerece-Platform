-- Query 1: Data Freshness Check
SELECT 'staging', MAX(loaded_at) as last_update FROM staging.transactions
UNION ALL
SELECT 'production', MAX(created_at) FROM production.transactions
UNION ALL
SELECT 'warehouse', MAX(created_at) FROM warehouse.fact_sales;

-- Query 2: Volume Trend Analysis (Last 30 days)
SELECT 
    date_key,
    SUM(line_total) as daily_revenue,
    COUNT(DISTINCT transaction_id) as daily_txns
FROM warehouse.fact_sales
GROUP BY date_key
ORDER BY date_key DESC
LIMIT 30;

-- Query 3: Data Quality Issues (Orphans)
SELECT 'txn_cust_orphan', COUNT(*) FROM production.transactions WHERE customer_id NOT IN (SELECT customer_id FROM production.customers)
UNION ALL
SELECT 'item_txn_orphan', COUNT(*) FROM production.transaction_items WHERE transaction_id NOT IN (SELECT transaction_id FROM production.transactions);
