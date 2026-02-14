import pandas as pd
import psycopg2
import yaml
import os
import json
from datetime import datetime
from io import StringIO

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

def truncate_staging_tables(conn):
    """Truncate all staging tables before loading."""
    tables = ['staging.transaction_items', 'staging.transactions', 'staging.products', 'staging.customers']
    with conn.cursor() as cur:
        for table in tables:
            cur.execute(f"TRUNCATE TABLE {table} CASCADE;")
    print("Staging tables truncated.")

def load_csv_to_staging(csv_path: str, table_name: str, conn) -> dict:
    """Load CSV to staging table using COPY command."""
    try:
        df = pd.read_csv(csv_path)
        
        # Create a StringIO buffer
        buffer = StringIO()
        df.to_csv(buffer, index=False, header=False)
        buffer.seek(0)
        
        with conn.cursor() as cur:
            # Get column names from DataFrame to ensure correct mapping
            columns = df.columns.tolist()
            col_str = ",".join(columns)
            
            cur.copy_expert(f"COPY {table_name} ({col_str}) FROM STDIN WITH CSV", buffer)
            row_count = cur.rowcount
            
        return {
            "status": "success",
            "rows_loaded": row_count
        }
    except Exception as e:
        return {
            "status": "failed",
            "error_message": str(e)
        }

def validate_staging_load(conn) -> dict:
    """Validate row counts in staging tables."""
    validation_results = {}
    tables = {
        'staging.customers': 'data/raw/customers.csv',
        'staging.products': 'data/raw/products.csv',
        'staging.transactions': 'data/raw/transactions.csv',
        'staging.transaction_items': 'data/raw/transaction_items.csv'
    }
    
    with conn.cursor() as cur:
        for table, file_path in tables.items():
            if not os.path.exists(file_path):
                continue
                
            # CSV Count
            csv_count = len(pd.read_csv(file_path))
            
            # DB Count
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            db_count = cur.fetchone()[0]
            
            validation_results[table] = {
                "csv_count": csv_count,
                "db_count": db_count,
                "match": csv_count == db_count
            }
            
    return validation_results

if __name__ == "__main__":
    config = load_config()
    conn = get_db_connection(config)
    
    summary = {
        "ingestion_timestamp": datetime.now().isoformat(),
        "tables_loaded": {}
    }
    
    try:
        # Atomic Transaction
        truncate_staging_tables(conn)
        
        load_map = [
            ('data/raw/customers.csv', 'staging.customers'),
            ('data/raw/products.csv', 'staging.products'),
            ('data/raw/transactions.csv', 'staging.transactions'),
            ('data/raw/transaction_items.csv', 'staging.transaction_items')
        ]
        
        for file_path, table_name in load_map:
            if os.path.exists(file_path):
                print(f"Loading {file_path} into {table_name}...")
                result = load_csv_to_staging(file_path, table_name, conn)
                summary["tables_loaded"][table_name] = result
            else:
                summary["tables_loaded"][table_name] = {"status": "failed", "error_message": "File not found"}
        
        conn.commit()
        print("Ingestion committed successfully.")
        
        # Post-load Validation
        validation = validate_staging_load(conn)
        summary["validation"] = validation
        
    except Exception as e:
        conn.rollback()
        print(f"Ingestion failed: {e}")
        summary["status"] = "failed"
        summary["error"] = str(e)
    finally:
        conn.close()
        
    # Save Summary
    with open('data/staging/ingestion_summary.json', 'w') as f:
        json.dump(summary, f, indent=4)
        
    print("Ingestion Summary saved.")
