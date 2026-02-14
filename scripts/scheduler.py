import time
import schedule
import subprocess
import logging
from datetime import datetime
import os

# Setup Logging
logging.basicConfig(
    filename='logs/scheduler_activity.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("Scheduler")

def job():
    logger.info("Starting scheduled pipeline execution...")
    try:
        # Run orchestrator as subprocess
        result = subprocess.run(
            ["python", "scripts/pipeline_orchestrator.py"],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            logger.info("Pipeline execution successful.")
        else:
            logger.error(f"Pipeline execution failed. Output: {result.stderr}")
            
    except Exception as e:
        logger.error(f"Scheduler failed to run pipeline: {e}")

def run_scheduler():
    # Schedule daily at specific time (e.g., 01:00 AM)
    # For demo/testing purposes, maybe run every X minutes or just check config
    # In real world: schedule.every().day.at("01:00").do(job)
    
    schedule.every().day.at("01:00").do(job)
    
    logger.info("Scheduler started. Waiting for next scheduled run...")
    
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    run_scheduler()
