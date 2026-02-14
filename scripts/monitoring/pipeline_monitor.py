import psycopg2
import yaml
import json
import os
import logging
from datetime import datetime, timedelta

# Setup Logging
logging.basicConfig(
    filename='logs/pipeline_monitor.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("Monitor")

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

def check_data_freshness(conn):
    """Check lag between staging and warehouse."""
    query = """
        SELECT updated_at FROM production.transactions ORDER BY updated_at DESC LIMIT 1
    """
    with conn.cursor() as cur:
        cur.execute(query)
        last_update = cur.fetchone()[0]
        
    if last_update:
        lag = datetime.now() - last_update
        hours_lag = lag.total_seconds() / 3600
        return {
            "status": "ok" if hours_lag < 25 else "warning",
            "last_update": last_update.isoformat(),
            "hours_lag": round(hours_lag, 2)
        }
    return {"status": "critical", "error": "No data found"}

def check_volume_anomalies(conn):
    """Simple checks for volume data."""
    query = "SELECT COUNT(*) FROM warehouse.fact_sales"
    with conn.cursor() as cur:
        cur.execute(query)
        count = cur.fetchone()[0]
        
    return {
        "status": "ok" if count > 0 else "critical",
        "total_records": count
    }

def run_checks():
    config = load_config()
    conn = get_db_connection(config)
    
    report = {
        "monitoring_timestamp": datetime.now().isoformat(),
        "checks": {}
    }
    
    try:
        report["checks"]["data_freshness"] = check_data_freshness(conn)
        report["checks"]["volume"] = check_volume_anomalies(conn)
        
        # Determine overall health
        statuses = [c["status"] for c in report["checks"].values()]
        if "critical" in statuses:
            report["pipeline_health"] = "critical"
            logger.critical("Pipeline health CRITICAL")
        elif "warning" in statuses:
            report["pipeline_health"] = "degraded"
            logger.warning("Pipeline health DEGRADED")
        else:
            report["pipeline_health"] = "healthy"
            logger.info("Pipeline health HEALTHY")
            
    except Exception as e:
        logger.error(f"Monitoring failed: {e}")
        report["pipeline_health"] = "unknown"
        report["error"] = str(e)
    finally:
        conn.close()
        
    with open('data/processed/monitoring_report.json', 'w') as f:
        json.dump(report, f, indent=4)

if __name__ == "__main__":
    run_checks()
