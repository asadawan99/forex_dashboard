import logging
from app import create_app
from scheduler.fetch_cot import update_cot_data

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    logger.info("Starting Daily COT Fetch...")
    
    # Create Flask app to get DB context
    app = create_app()
    if not app:
        logger.error("Failed to create app. Check DB connection.")
        return
        
    # Update ALL assets (latest report only)
    # full_history=False because we only need the latest weekly report
    update_cot_data(app, target_asset=None, full_history=False)
    
    logger.info("Daily Fetch Complete.")

if __name__ == "__main__":
    main()
