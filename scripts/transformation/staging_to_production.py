import pandas as pd
import psycopg2
import yaml
import json
import os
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

def cleanse_customer_data(df: pd.DataFrame) -> pd.DataFrame:
    """Cleanse customer data (trim, lowercase email)."""
    df['email'] = df['email'].str.lower().str.strip()
    df['first_name'] = df['first_name'].str.strip().str.title()
    df['last_name'] = df['last_name'].str.strip().str.title()
    df['phone'] = df['phone'].str.replace(r'[^0-9+]', '', regex=True)
    return df

def cleanse_product_data(df: pd.DataFrame) -> pd.DataFrame:
    """Cleanse product data (trim)."""
    df['product_name'] = df['product_name'].str.strip()
    return df

def apply_business_rules(df: pd.DataFrame, rule_type: str) -> pd.DataFrame:
    """Apply business rules to dataframe."""
    if rule_type == 'transactions':
        # Remove invalid transactions
        df = df[df['total_amount'] > 0].copy()
    elif rule_type == 'transaction_items':
        df = df[df['quantity'] > 0].copy()
        
    return df

def load_to_production(df: pd.DataFrame, table_name: str, conn, strategy: str) -> dict:
    """Load dataframe to production table."""
    try:
        with conn.cursor() as cur:
            if strategy == 'truncate_reload':
                cur.execute(f"TRUNCATE TABLE production.{table_name} CASCADE;")
                
                # Insert data (using batch execute_values or simple executemany)
                # For simplicity here using to_sql mechanism equivalent via cursor
                columns = list(df.columns)
                # Exclude columns not in DB if any (like load metadata if not needed)
                # Assuming df matches table structure roughly
                
                values = [tuple(x) for x in df.to_numpy()]
                cols_str = ','.join(columns)
                vals_str = ','.join(['%s'] * len(columns))
                query = f"INSERT INTO production.{table_name} ({cols_str}) VALUES ({vals_str})"
                
                cur.executemany(query, values)
                
            elif strategy == 'incremental':
                # Insert only new records (ON CONFLICT DO NOTHING)
                columns = list(df.columns)
                values = [tuple(x) for x in df.to_numpy()]
                cols_str = ','.join(columns)
                vals_str = ','.join(['%s'] * len(columns))
                
                # Determine PK for conflict
                pk = 'transaction_id' if 'transaction_id' in columns else 'item_id'
                if table_name == 'transaction_items': pk = 'item_id'
                
                query = f"""
                    INSERT INTO production.{table_name} ({cols_str}) 
                    VALUES ({vals_str})
                    ON CONFLICT ({pk}) DO NOTHING
                """
                
                cur.executemany(query, values)
                
            return {"status": "success", "rows_processed": len(df)}
            
    except Exception as e:
        print(f"Error loading {table_name}: {e}")
        return {"status": "failed", "error": str(e)}

if __name__ == "__main__":
    config = load_config()
    conn = get_db_connection(config)
    
    summary = {
        "timestamp": datetime.now().isoformat(),
        "transformations": {}
    }
    
    try:
        # 1. Customers (Full Reload)
        print("Processing Customers...")
        df_cust = pd.read_sql("SELECT * FROM staging.customers", conn)
        df_cust = cleanse_customer_data(df_cust)
        # Drop loaded_at as production uses created_at default
        if 'loaded_at' in df_cust.columns: df_cust.drop(columns=['loaded_at'], inplace=True)
        
        load_result = load_to_production(df_cust, "customers", conn, "truncate_reload")
        summary["transformations"]["customers"] = load_result
        conn.commit()

        # 2. Products (Full Reload)
        print("Processing Products...")
        df_prod = pd.read_sql("SELECT * FROM staging.products", conn)
        df_prod = cleanse_product_data(df_prod)
        if 'loaded_at' in df_prod.columns: df_prod.drop(columns=['loaded_at'], inplace=True)
        
        load_result = load_to_production(df_prod, "products", conn, "truncate_reload")
        summary["transformations"]["products"] = load_result
        conn.commit()
        
        # 3. Transactions (Incremental)
        print("Processing Transactions...")
        df_txn = pd.read_sql("SELECT * FROM staging.transactions", conn)
        df_txn = apply_business_rules(df_txn, "transactions")
        if 'loaded_at' in df_txn.columns: df_txn.drop(columns=['loaded_at'], inplace=True)
        
        load_result = load_to_production(df_txn, "transactions", conn, "incremental")
        summary["transformations"]["transactions"] = load_result
        conn.commit()
        
        # 4. Transaction Items (Incremental)
        print("Processing Transaction Items...")
        df_items = pd.read_sql("SELECT * FROM staging.transaction_items", conn)
        df_items = apply_business_rules(df_items, "transaction_items")
        if 'loaded_at' in df_items.columns: df_items.drop(columns=['loaded_at'], inplace=True)
        
        load_result = load_to_production(df_items, "transaction_items", conn, "incremental")
        summary["transformations"]["transaction_items"] = load_result
        conn.commit()
        
        print("Transformation Complete.")
        
    except Exception as e:
        conn.rollback()
        print(f"Transformation Failed: {e}")
        summary["status"] = "failed"
        summary["error"] = str(e)
    finally:
        conn.close()
        
    with open('data/processed/transformation_summary.json', 'w') as f:
        json.dump(summary, f, indent=4)
