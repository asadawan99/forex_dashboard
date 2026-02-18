import argparse
import logging
from app import create_app
from scheduler.fetch_cot import update_cot_data

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    parser = argparse.ArgumentParser(description="Refresh COT Data for a specific asset.")
    parser.add_argument("currency", help="Currency code (e.g., EUR, GBP, USD, GOLD)")
    parser.add_argument("--history", action="store_true", help="Include full history (slow)")
    
    args = parser.parse_args()
    
    currency = args.currency.upper()
    full_history = args.history
    
    print(f"Refreshing data for {currency}...")
    if full_history:
        print("Note: Full history download enabled. This may take a few minutes.")
        
    app = create_app()
    update_cot_data(app, target_asset=currency, full_history=full_history)
    print("Done.")

if __name__ == "__main__":
    main()
