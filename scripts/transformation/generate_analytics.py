import pandas as pd
import psycopg2
import yaml
import json
import os
import time
from datetime import datetime

def load_config():
    with open('config/config.yaml', 'r') as file:
        return yaml.safe_load(file)

def get_db_connection(config):
    return psycopg2.connect(
        host=os.environ.get('DB_HOST', config['database']['host']),
        port=os.environ.get('DB_PORT', config['database']['port']),
        dbname=os.environ.get('DB_NAME', config['database']['name']),
        user=os.environ.get('DB_USER', config['database']['user']),
        password=os.environ.get('DB_PASSWORD', config['database']['password'])
    )

def execute_query(conn, query_sql) -> pd.DataFrame:
    return pd.read_sql_query(query_sql, conn)

def load_queries(sql_file_path):
    with open(sql_file_path, 'r') as f:
        file_content = f.read()
    
    # Very basic splitter based on "-- Query X" comments or similar, 
    # but since queries are usually executed one by one for named outputs,
    # we'll map them manually or parse them.
    # For robustness in this script, I'll hardcode the mapping to file output names
    # by splitting on semicolon, but better to have named queries.
    # Let's parse strictly by "-- Query N:" header if possible or just read all.
    
    # Strategy: Read whole file, split by semicolon, strip whitespace
    queries = [q.strip() for q in file_content.split(';') if q.strip()]
    return queries

if __name__ == "__main__":
    config = load_config()
    conn = get_db_connection(config)
    
    # Ensure output directory exists
    os.makedirs('data/processed/analytics', exist_ok=True)
    
    # Define query mapping manually to ensure correct filenames
    # This mirrors the SQL file structure
    query_map = [
        ("query1_top_products", """
            SELECT p.product_name, p.category, SUM(f.line_total) as total_revenue, SUM(f.quantity) as units_sold, AVG(f.unit_price) as avg_price
            FROM warehouse.fact_sales f JOIN warehouse.dim_products p ON f.product_key = p.product_key
            GROUP BY p.product_name, p.category ORDER BY total_revenue DESC LIMIT 10
        """),
        ("query2_monthly_trend", """
            SELECT d.year || '-' || LPAD(d.month::text, 2, '0') as year_month, SUM(f.line_total) as total_revenue, COUNT(DISTINCT f.transaction_id) as total_transactions, SUM(f.line_total) / COUNT(DISTINCT f.transaction_id) as average_order_value, COUNT(DISTINCT f.customer_key) as unique_customers
            FROM warehouse.fact_sales f JOIN warehouse.dim_date d ON f.date_key = d.date_key
            GROUP BY year_month ORDER BY year_month
        """),
        ("query3_customer_segmentation", """
            WITH customer_spending AS (SELECT customer_key, SUM(line_total) as total_spent FROM warehouse.fact_sales GROUP BY customer_key)
            SELECT CASE WHEN total_spent < 1000 THEN '$0-$1,000' WHEN total_spent < 5000 THEN '$1,000-$5,000' WHEN total_spent < 10000 THEN '$5,000-$10,000' ELSE '$10,000+' END as spending_segment, COUNT(customer_key) as customer_count, SUM(total_spent) as total_revenue, AVG(total_spent) as avg_transaction_value
            FROM customer_spending GROUP BY 1 ORDER BY total_revenue DESC
        """),
        ("query4_category_performance", """
            SELECT p.category, SUM(f.line_total) as total_revenue, SUM(f.profit) as total_profit, (SUM(f.profit) / SUM(f.line_total)) * 100 as profit_margin_pct, SUM(f.quantity) as units_sold
            FROM warehouse.fact_sales f JOIN warehouse.dim_products p ON f.product_key = p.product_key
            GROUP BY p.category ORDER BY total_revenue DESC
        """),
        ("query5_payment_distribution", """
            SELECT pm.payment_method_name, COUNT(DISTINCT f.transaction_id) as transaction_count, SUM(f.line_total) as total_revenue, (COUNT(DISTINCT f.transaction_id)::decimal / (SELECT COUNT(DISTINCT transaction_id) FROM warehouse.fact_sales)) * 100 as pct_of_transactions, (SUM(f.line_total) / (SELECT SUM(line_total) FROM warehouse.fact_sales)) * 100 as pct_of_revenue
            FROM warehouse.fact_sales f JOIN warehouse.dim_payment_method pm ON f.payment_method_key = pm.payment_method_key
            GROUP BY pm.payment_method_name ORDER BY total_revenue DESC
        """),
        ("query6_geographic_analysis", """
            SELECT c.state, SUM(f.line_total) as total_revenue, COUNT(DISTINCT f.customer_key) as total_customers, SUM(f.line_total) / COUNT(DISTINCT f.customer_key) as avg_revenue_per_customer
            FROM warehouse.fact_sales f JOIN warehouse.dim_customers c ON f.customer_key = c.customer_key
            GROUP BY c.state ORDER BY total_revenue DESC LIMIT 10
        """),
        ("query7_customer_lifetime_value", """
            SELECT c.customer_id, c.first_name || ' ' || c.last_name as full_name, SUM(f.line_total) as total_spent, COUNT(DISTINCT f.transaction_id) as transaction_count, CURRENT_DATE - c.effective_date as days_since_registration, SUM(f.line_total) / COUNT(DISTINCT f.transaction_id) as avg_order_value
            FROM warehouse.fact_sales f JOIN warehouse.dim_customers c ON f.customer_key = c.customer_key
            GROUP BY c.customer_id, full_name, c.effective_date ORDER BY total_spent DESC LIMIT 10
        """),
        ("query8_product_profitability", """
            SELECT p.product_name, p.category, SUM(f.profit) as total_profit, (SUM(f.profit) / SUM(f.line_total)) * 100 as profit_margin, SUM(f.line_total) as revenue, SUM(f.quantity) as units_sold
            FROM warehouse.fact_sales f JOIN warehouse.dim_products p ON f.product_key = p.product_key
            GROUP BY p.product_name, p.category ORDER BY total_profit DESC LIMIT 10
        """),
        ("query9_day_of_week_pattern", """
            SELECT d.day_name, AVG(daily_revenue) as avg_daily_revenue, AVG(daily_txns) as avg_daily_transactions, SUM(daily_revenue) as total_revenue
            FROM (SELECT date_key, SUM(line_total) as daily_revenue, COUNT(DISTINCT transaction_id) as daily_txns FROM warehouse.fact_sales GROUP BY date_key) daily_stats
            JOIN warehouse.dim_date d ON daily_stats.date_key = d.date_key GROUP BY d.day_name ORDER BY avg_daily_revenue DESC
        """),
        ("query10_discount_impact", """
            SELECT CASE WHEN (f.discount_amount / NULLIF(f.unit_price * f.quantity, 0)) * 100 = 0 THEN '0%' WHEN (f.discount_amount / NULLIF(f.unit_price * f.quantity, 0)) * 100 between 1 and 10 THEN '1-10%' WHEN (f.discount_amount / NULLIF(f.unit_price * f.quantity, 0)) * 100 between 11 and 25 THEN '11-25%' WHEN (f.discount_amount / NULLIF(f.unit_price * f.quantity, 0)) * 100 between 26 and 50 THEN '26-50%' ELSE '50%+' END as discount_range, AVG((f.discount_amount / NULLIF(f.unit_price * f.quantity, 0)) * 100) as avg_discount_pct, SUM(f.quantity) as total_quantity_sold, SUM(f.line_total) as total_revenue, AVG(f.line_total) as avg_line_total
            FROM warehouse.fact_sales f WHERE f.quantity > 0 GROUP BY 1 ORDER BY total_revenue DESC
        """)
    ]
    
    summary = {
        "generation_timestamp": datetime.now().isoformat(),
        "query_results": {},
        "total_execution_time_seconds": 0
    }
    
    total_start = time.time()
    
    try:
        for name, query in query_map:
            print(f"Executing {name}...")
            start_time = time.time()
            df = execute_query(conn, query)
            duration = (time.time() - start_time) * 1000 # ms
            
            output_file = f"data/processed/analytics/{name}.csv"
            df.to_csv(output_file, index=False)
            
            summary["query_results"][name] = {
                "rows": len(df),
                "columns": len(df.columns),
                "execution_time_ms": round(duration, 2)
            }
            
    except Exception as e:
        print(f"Analytics generation failed: {e}")
        summary["error"] = str(e)
    finally:
        conn.close()
        
    summary["total_execution_time_seconds"] = round(time.time() - total_start, 2)
    
    with open('data/processed/analytics/analytics_summary.json', 'w') as f:
        json.dump(summary, f, indent=4)
        
    print("Analytics Generated.")
