import os
import time
import logging
from datetime import datetime, timedelta

# Setup Logging
logging.basicConfig(
    filename='logs/scheduler_activity.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("Cleanup")

def cleanup_old_files(days_to_keep=7):
    """Remove files older than N days from specific directories."""
    directories = [
        'data/raw',
        'data/staging',
        'logs'
    ]
    
    cutoff_time = time.time() - (days_to_keep * 86400)
    
    logger.info(f"Starting cleanup for files older than {days_to_keep} days.")
    
    for directory in directories:
        if not os.path.exists(directory):
            continue
            
        for filename in os.listdir(directory):
            file_path = os.path.join(directory, filename)
            
            # Skip metadata/report files
            if "metadata" in filename or "report" in filename or "summary" in filename or ".gitkeep" in filename:
                continue
                
            try:
                if os.path.isfile(file_path):
                    file_mtime = os.path.getmtime(file_path)
                    if file_mtime < cutoff_time:
                        os.remove(file_path)
                        logger.info(f"Deleted old file: {file_path}")
            except Exception as e:
                logger.error(f"Error deleting {file_path}: {e}")
                
    logger.info("Cleanup complete.")

if __name__ == "__main__":
    cleanup_old_files()
