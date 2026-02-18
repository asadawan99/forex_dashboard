import os
import time
import logging
import requests
from datetime import datetime
from dotenv import load_dotenv
import pandas as pd
import psycopg2
from psycopg2.extras import execute_batch

# --- Config ---
CURRENCIES = ['USD', 'EUR', 'JPY', 'GBP', 'AUD', 'CAD', 'CHF', 'NZD']
FOREX_PAIRS = [
    'EUR/USD', 'GBP/USD', 'USD/JPY', 'USD/CHF', 'AUD/USD', 'USD/CAD', 'NZD/USD',
    'EUR/GBP', 'EUR/JPY', 'GBP/JPY', 'CHF/JPY', 'EUR/CHF', 'AUD/JPY', 'CAD/JPY',
    'NZD/JPY', 'GBP/CHF', 'AUD/CHF', 'CAD/CHF', 'NZD/CHF', 'EUR/AUD', 'GBP/AUD',
    'AUD/CAD', 'NZD/CAD', 'EUR/CAD', 'GBP/CAD', 'EUR/NZD', 'GBP/NZD', 'AUD/NZD', 'CAD/NZD'
]
TIMEFRAMES = ['1h', '4h', '1day']
MAX_CANDLES = 5000
REQUESTS_PER_MIN = 8
RETRY_LIMIT = 3
RETRY_BACKOFF = 10  # seconds

# --- Logging ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger(__name__)

# --- Load env and connect to DB ---
load_dotenv(os.path.join(os.path.dirname(__file__), 'config.env'))
DATABASE_URL = os.getenv('DATABASE_URL')
TWELVE_DATA_API_KEY = os.getenv('TWELVE_DATA_API_KEY')
TWELVE_DATA_BASE_URL = "https://api.twelvedata.com/time_series"

# --- Helper: Insert price data into DB ---
def insert_price_data(df):
    if df.empty:
        return 0
    df['datetime'] = pd.to_datetime(df['datetime'])
    records = df.to_dict(orient='records')
    insert_sql = '''
        INSERT INTO price_data (pair, interval, datetime, open, high, low, close, volume)
        VALUES (%(pair)s, %(interval)s, %(datetime)s, %(open)s, %(high)s, %(low)s, %(close)s, %(volume)s)
        ON CONFLICT (pair, interval, datetime) DO NOTHING
    '''
    try:
        with psycopg2.connect(DATABASE_URL) as conn:
            with conn.cursor() as cur:
                execute_batch(cur, insert_sql, records, page_size=100)
                conn.commit()
        logger.info(f"Inserted {len(records)} rows into price_data.")
        return len(records)
    except Exception as e:
        logger.error(f"Error inserting price data: {e}")
        return 0

# --- Helper: Fetch candles from Twelve Data ---
def fetch_candles(pair, interval, max_candles=MAX_CANDLES):
    params = {
        'symbol': pair,
        'interval': interval,
        'outputsize': max_candles,
        'apikey': TWELVE_DATA_API_KEY,
        'format': 'JSON',
        'order': 'ASC',
    }
    for attempt in range(1, RETRY_LIMIT + 1):
        try:
            logger.info(f"Fetching {max_candles} candles for {pair} {interval} (attempt {attempt})...")
            response = requests.get(TWELVE_DATA_BASE_URL, params=params, timeout=30)
            if response.status_code == 429:
                logger.warning("Rate limit hit. Backing off...")
                time.sleep(RETRY_BACKOFF * attempt)
                continue
            response.raise_for_status()
            data = response.json()
            if 'status' in data and data['status'] == 'error':
                logger.error(f"API Error for {pair} {interval}: {data.get('message', 'Unknown error')}")
                return pd.DataFrame()
            if 'values' not in data:
                logger.warning(f"No data returned for {pair} {interval}")
                return pd.DataFrame()
            candles = []
            for candle in data['values']:
                try:
                    candles.append({
                        'pair': pair,
                        'interval': interval,
                        'datetime': candle['datetime'],
                        'open': float(candle['open']),
                        'high': float(candle['high']),
                        'low': float(candle['low']),
                        'close': float(candle['close']),
                        'volume': float(candle.get('volume', 0))
                    })
                except Exception as e:
                    logger.warning(f"Error parsing candle for {pair} {interval}: {e}")
            return pd.DataFrame(candles)
        except Exception as e:
            logger.error(f"Error fetching candles for {pair} {interval}: {e}")
            time.sleep(RETRY_BACKOFF * attempt)
    return pd.DataFrame()

# Per-timeframe candle limits
CANDLE_LIMITS = {
    '1h': 2400,
    '4h': 600,
    '1day': 250
}

# --- Main script ---
def main():
    req_count = 0
    for interval in TIMEFRAMES:
        limit = CANDLE_LIMITS.get(interval, MAX_CANDLES)
        for pair in FOREX_PAIRS:
            df = fetch_candles(pair, interval, max_candles=limit)
            req_count += 1
            if not df.empty:
                insert_price_data(df)
            else:
                logger.warning(f"No data for {pair} {interval}")
            # Rate limit: 8 requests per minute
            if req_count % REQUESTS_PER_MIN == 0:
                logger.info("Sleeping for 60 seconds to respect rate limits...")
                time.sleep(60)
    logger.info("Done populating price_data table.")

if __name__ == "__main__":
    main() 