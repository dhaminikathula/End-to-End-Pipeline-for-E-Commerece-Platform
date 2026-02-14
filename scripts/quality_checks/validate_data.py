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

def check_null_values(conn, schema: str) -> dict:
    """Check for NULL values in mandatory columns."""
    checks = {
        'customers': ['customer_id', 'email', 'registration_date'],
        'products': ['product_id', 'product_name', 'price'],
        'transactions': ['transaction_id', 'customer_id', 'transaction_date', 'total_amount'],
        'transaction_items': ['item_id', 'transaction_id', 'product_id', 'quantity', 'line_total']
    }
    
    results = {"status": "passed", "violations": 0, "details": {}}
    
    with conn.cursor() as cur:
        for table, columns in checks.items():
            for col in columns:
                query = f"SELECT COUNT(*) FROM {schema}.{table} WHERE {col} IS NULL"
                cur.execute(query)
                count = cur.fetchone()[0]
                if count > 0:
                    results["status"] = "failed"
                    results["violations"] += count
                    results["details"][f"{table}.{col}"] = count
                    
    return results

def check_duplicates(conn, schema: str) -> dict:
    """Check for duplicate primary keys."""
    checks = {
        'customers': 'customer_id',
        'products': 'product_id',
        'transactions': 'transaction_id',
        'transaction_items': 'item_id'
    }
    
    results = {"status": "passed", "duplicates_found": 0, "details": {}}
    
    with conn.cursor() as cur:
        for table, pk in checks.items():
            query = f"""
                SELECT COUNT(*) FROM (
                    SELECT {pk}, COUNT(*) 
                    FROM {schema}.{table} 
                    GROUP BY {pk} 
                    HAVING COUNT(*) > 1
                ) AS dups
            """
            cur.execute(query)
            count = cur.fetchone()[0]
            if count > 0:
                results["status"] = "failed"
                results["duplicates_found"] += count
                results["details"][table] = count
                
    return results

def check_referential_integrity(conn, schema: str) -> dict:
    """Check for orphan records."""
    checks = [
        ('transactions', 'customer_id', 'customers', 'customer_id'),
        ('transaction_items', 'transaction_id', 'transactions', 'transaction_id'),
        ('transaction_items', 'product_id', 'products', 'product_id')
    ]
    
    results = {"status": "passed", "orphan_records": 0, "details": {}}
    
    with conn.cursor() as cur:
        for child_table, fk, parent_table, pk in checks:
            query = f"""
                SELECT COUNT(*) 
                FROM {schema}.{child_table} c
                LEFT JOIN {schema}.{parent_table} p ON c.{fk} = p.{pk}
                WHERE p.{pk} IS NULL
            """
            cur.execute(query)
            count = cur.fetchone()[0]
            if count > 0:
                results["status"] = "failed"
                results["orphan_records"] += count
                results["details"][f"{child_table}.{fk}->{parent_table}"] = count
                
    return results

def check_data_ranges(conn, schema: str) -> dict:
    """Check for invalid numeric ranges."""
    checks = [
        ('products', 'price', '< 0'),
        ('products', 'cost', '< 0'),
        ('transactions', 'total_amount', '< 0'),
        ('transaction_items', 'quantity', '<= 0'),
        ('transaction_items', 'unit_price', '< 0'),
        ('transaction_items', 'discount_percentage', 'NOT BETWEEN 0 AND 100')
    ]
    
    results = {"status": "passed", "violations": 0, "details": {}}
    
    with conn.cursor() as cur:
        for table, col, condition in checks:
            query = f"SELECT COUNT(*) FROM {schema}.{table} WHERE {col} {condition}"
            cur.execute(query)
            count = cur.fetchone()[0]
            if count > 0:
                results["status"] = "failed"
                results["violations"] += count
                results["details"][f"{table}.{col} {condition}"] = count
                
    return results

def calculate_quality_score(check_results: dict) -> float:
    weights = {
        'null_checks': 0.2,
        'duplicate_checks': 0.3,
        'referential_integrity': 0.4,
        'range_checks': 0.1
    }
    
    score = 100.0
    for check_name, result in check_results.items():
        if result['status'] == 'failed':
            # Simple penalty: subtract weight * 100 if failed
            # Refined: score based on % of violations could be better, but binary for now
            score -= (weights.get(check_name, 0.1) * 100)
            
    return max(0.0, score)

if __name__ == "__main__":
    config = load_config()
    conn = get_db_connection(config)
    
    try:
        report = {
            "check_timestamp": datetime.now().isoformat(),
            "checks_performed": {}
        }
        
        schema = "staging"
        print(f"Running quality checks on {schema} schema...")
        
        report["checks_performed"]["null_checks"] = check_null_values(conn, schema)
        report["checks_performed"]["duplicate_checks"] = check_duplicates(conn, schema)
        report["checks_performed"]["referential_integrity"] = check_referential_integrity(conn, schema)
        report["checks_performed"]["range_checks"] = check_data_ranges(conn, schema)
        
        report["overall_quality_score"] = calculate_quality_score(report["checks_performed"])
        
        # Determine grade
        score = report["overall_quality_score"]
        if score >= 90: report["quality_grade"] = "A"
        elif score >= 80: report["quality_grade"] = "B"
        elif score >= 70: report["quality_grade"] = "C"
        elif score >= 60: report["quality_grade"] = "D"
        else: report["quality_grade"] = "F"
        
        print(f"Quality Score: {score} (Grade: {report['quality_grade']})")
        
        with open('data/staging/quality_report.json', 'w') as f:
            json.dump(report, f, indent=4)
            
        print("Quality Report saved.")
        
    except Exception as e:
        print(f"Quality checks failed: {e}")
    finally:
        conn.close()
