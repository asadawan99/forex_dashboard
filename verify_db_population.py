# from app import create_app
import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv('config.env')
db_url = os.getenv('DATABASE_URL')
if not db_url:
    db_url = 'sqlite:///forex_dashboard.db'

engine = create_engine(db_url, echo=False)

with engine.connect() as conn:
    print("Connected to DB.")
    
    # Check EUR Data
    print("\n--- EUR Data (Latest 5) ---")
    try:
        result = conn.execute(text("SELECT date, net_non_commercial FROM cot_eur ORDER BY date DESC LIMIT 5"))
        for row in result:
            print(f"Date: {row[0]} | Net NC: {row[1]}")
    except Exception as e:
        print(f"Error checking EUR: {e}")

    # Check Gold
    print("\n--- GOLD Data (Latest 5) ---")
    try:
        result = conn.execute(text("SELECT date, net_non_commercial FROM cot_gold ORDER BY date DESC LIMIT 5"))
        for row in result:
            print(f"Date: {row[0]} | Net NC: {row[1]}")
            if abs(row[1]) < 50000:
                print("WARNING: Net NC seems low for Gold (possible Micro contract?)")
    except Exception as e:
         print(f"Error checking GOLD: {e}")

    # Check USD
    print("\n--- USD Data (Latest 5) ---")
    try:
        result = conn.execute(text("SELECT date, net_non_commercial FROM cot_usd ORDER BY date DESC LIMIT 5"))
        for row in result:
            print(f"Date: {row[0]} | Net NC: {row[1]}")
    except Exception as e:
         print(f"Error checking USD: {e}")

    # Check BTC
    print("\n--- BTC Data (Latest 5) ---")
    try:
        result = conn.execute(text("SELECT date, net_non_commercial, open_interest FROM cot_btc ORDER BY date DESC LIMIT 5"))
        for row in result:
            print(f"Date: {row[0]} | Net NC: {row[1]} | OI: {row[2]}")
    except Exception as e:
         print(f"Error checking BTC: {e}")
