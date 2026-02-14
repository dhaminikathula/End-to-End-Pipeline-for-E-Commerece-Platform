import pandas as pd
import psycopg2
import yaml
import os
from datetime import datetime, timedelta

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

def build_dim_date(conn, start_year=2024, end_year=2024):
    """Populate dim_date for given years."""
    start_date = datetime(start_year, 1, 1)
    end_date = datetime(end_year, 12, 31)
    delta = timedelta(days=1)
    
    dates = []
    curr = start_date
    while curr <= end_date:
        dates.append({
            'date_key': int(curr.strftime('%Y%m%d')),
            'full_date': curr.date(),
            'year': curr.year,
            'quarter': (curr.month - 1) // 3 + 1,
            'month': curr.month,
            'month_name': curr.strftime('%B'),
            'day': curr.day,
            'day_name': curr.strftime('%A'),
            'week_of_year': curr.isocalendar()[1],
            'is_weekend': curr.weekday() >= 5
        })
        curr += delta
        
    df = pd.DataFrame(dates)
    
    # Load to DB (Full Reload for Date Dim)
    with conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE warehouse.dim_date CASCADE;")
        
        args_str = ','.join(cur.mogrify("(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", x).decode('utf-8') for x in df.to_numpy())
        cur.execute("INSERT INTO warehouse.dim_date VALUES " + args_str)
        
    print(f"Loaded {len(df)} dates into dim_date.")

def build_dim_customers(conn):
    """Load dim_customers with SCD Type 2."""
    # Simplified Type 2: For this initial load, we assume all are new/current
    # Real Type 2 would compare against existing and handle updates
    
    query = """
    INSERT INTO warehouse.dim_customers 
    (customer_id, first_name, last_name, email, city, state, country, age_group, effective_date, is_current)
    SELECT 
        customer_id, first_name, last_name, email, city, state, country, age_group, 
        CURRENT_DATE, TRUE
    FROM production.customers
    ON CONFLICT (customer_key) DO NOTHING;
    """
    with conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE warehouse.dim_customers CASCADE;") # Simplification for re-runnability
        cur.execute(query)
    print("Loaded dim_customers.")

def build_dim_products(conn):
    """Load dim_products with SCD Type 2."""
    query = """
    INSERT INTO warehouse.dim_products 
    (product_id, product_name, category, sub_category, brand, price, effective_date, is_current)
    SELECT 
        product_id, product_name, category, sub_category, brand, price, 
        CURRENT_DATE, TRUE
    FROM production.products
    ON CONFLICT (product_key) DO NOTHING;
    """
    with conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE warehouse.dim_products CASCADE;")
        cur.execute(query)
    print("Loaded dim_products.")
    
def build_dim_payment_method(conn):
    """Load payment methods."""
    methods = [
        ('Credit Card', 'Online'), ('Debit Card', 'Online'), ('UPI', 'Online'), 
        ('Net Banking', 'Online'), ('Cash on Delivery', 'Offline')
    ]
    with conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE warehouse.dim_payment_method CASCADE;")
        for m in methods:
            cur.execute("INSERT INTO warehouse.dim_payment_method (payment_method_name, payment_type) VALUES (%s, %s)", m)
    print("Loaded dim_payment_method.")

def build_fact_sales(conn):
    """Load fact_sales by joining staging/production with dimensions."""
    query = """
    INSERT INTO warehouse.fact_sales 
    (date_key, customer_key, product_key, payment_method_key, transaction_id, item_id, quantity, unit_price, discount_amount, line_total, profit, created_at)
    SELECT 
        TO_NUMBER(TO_CHAR(t.transaction_date, 'YYYYMMDD'), '99999999') as date_key,
        dc.customer_key,
        dp.product_key,
        dpm.payment_method_key,
        t.transaction_id,
        ti.item_id,
        ti.quantity,
        ti.unit_price,
        (ti.quantity * ti.unit_price * (ti.discount_percentage/100)) as discount_amount,
        ti.line_total,
        (ti.line_total - (p.cost * ti.quantity)) as profit,
        CURRENT_TIMESTAMP
    FROM production.transactions t
    JOIN production.transaction_items ti ON t.transaction_id = ti.transaction_id
    JOIN production.products p ON ti.product_id = p.product_id
    -- Lookup Dimensions (SCD Type 2: is_current=TRUE)
    JOIN warehouse.dim_customers dc ON t.customer_id = dc.customer_id AND dc.is_current = TRUE
    JOIN warehouse.dim_products dp ON ti.product_id = dp.product_id AND dp.is_current = TRUE
    JOIN warehouse.dim_payment_method dpm ON t.payment_method = dpm.payment_method_name
    """
    with conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE warehouse.fact_sales CASCADE;")
        cur.execute(query)
    print("Loaded fact_sales.")

def build_aggregates(conn):
    """Populate aggregate tables."""
    queries = [
        """
        INSERT INTO warehouse.agg_daily_sales
        SELECT date_key, COUNT(DISTINCT transaction_id), SUM(line_total), SUM(profit), COUNT(DISTINCT customer_key)
        FROM warehouse.fact_sales
        GROUP BY date_key;
        """,
        """
        INSERT INTO warehouse.agg_product_performance
        SELECT product_key, SUM(quantity), SUM(line_total), SUM(profit), AVG(discount_amount/NULLIF(unit_price*quantity,0)*100)
        FROM warehouse.fact_sales
        GROUP BY product_key;
        """
    ]
    with conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE warehouse.agg_daily_sales;")
        cur.execute("TRUNCATE TABLE warehouse.agg_product_performance;")
        for q in queries:
            cur.execute(q)
    print("Loaded aggregates.")

if __name__ == "__main__":
    config = load_config()
    conn = get_db_connection(config)
    
    try:
        build_dim_date(conn)
        build_dim_payment_method(conn)
        build_dim_customers(conn)
        build_dim_products(conn)
        build_fact_sales(conn)
        build_aggregates(conn)
        conn.commit()
        print("Warehouse Load Complete.")
    except Exception as e:
        conn.rollback()
        print(f"Warehouse Load Failed: {e}")
    finally:
        conn.close()
