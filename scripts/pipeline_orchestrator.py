import sys
import yaml
import json
import logging
import time
import subprocess
import os
from datetime import datetime

# Setup Logging
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
log_file = f"logs/pipeline_orchestrator_{timestamp}.log"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("PipelineOrchestrator")

def load_config():
    with open('config/config.yaml', 'r') as file:
        return yaml.safe_load(file)

def run_step(step_name, command, retry_attempts=3):
    """Execute a pipeline step with retries."""
    logger.info(f"Starting Step: {step_name}")
    start_time = time.time()
    
    for attempt in range(1, retry_attempts + 1):
        try:
            logger.info(f"Attempt {attempt}/{retry_attempts} for {step_name}")
            result = subprocess.run(command, check=True, capture_output=True, text=True, shell=True)
            logger.info(f"Step {step_name} completed successfully.")
            logger.debug(f"Output: {result.stdout}")
            
            duration = round(time.time() - start_time, 2)
            return {
                "status": "success",
                "duration_seconds": duration,
                "retry_attempts": attempt - 1
            }
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Error in step {step_name}: {e.stderr}")
            if attempt < retry_attempts:
                wait_time = 2 ** attempt # Exponential backoff: 2, 4, 8s
                logger.info(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
            else:
                logger.critical(f"Step {step_name} failed after {retry_attempts} attempts.")
                return {
                    "status": "failed",
                    "duration_seconds": round(time.time() - start_time, 2),
                    "retry_attempts": retry_attempts,
                    "error_message": e.stderr
                }

def orchestrate_pipeline():
    config = load_config()
    pipeline_report = {
        "pipeline_execution_id": f"PIPE_{timestamp}",
        "start_time": datetime.now().isoformat(),
        "steps_executed": {},
        "status": "pending"
    }
    
    steps = [
        ("Data Generation", "python scripts/data_generation/generate_data.py"),
        ("Data Ingestion", "python scripts/ingestion/ingest_to_staging.py"),
        ("Data Quality Checks", "python scripts/quality_checks/validate_data.py"),
        ("Transformation (ETL)", "python scripts/transformation/staging_to_production.py"),
        ("Warehouse Load", "python scripts/transformation/load_warehouse.py"),
        ("Analytics Generation", "python scripts/transformation/generate_analytics.py")
    ]
    
    pipeline_failed = False
    
    for step_name, command in steps:
        result = run_step(step_name, command)
        pipeline_report["steps_executed"][step_name] = result
        
        if result["status"] == "failed":
            pipeline_failed = True
            logger.error("Pipeline stopped due to step failure.")
            break
            
    pipeline_report["end_time"] = datetime.now().isoformat()
    start_dt = datetime.fromisoformat(pipeline_report["start_time"])
    end_dt = datetime.fromisoformat(pipeline_report["end_time"])
    pipeline_report["total_duration_seconds"] = (end_dt - start_dt).total_seconds()
    pipeline_report["status"] = "failed" if pipeline_failed else "success"
    
    # Save Report
    with open('data/processed/pipeline_execution_report.json', 'w') as f:
        json.dump(pipeline_report, f, indent=4)
        
    logger.info(f"Pipeline finished with status: {pipeline_report['status']}")
    
    if pipeline_failed:
        sys.exit(1)

if __name__ == "__main__":
    orchestrate_pipeline()
