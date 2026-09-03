import os
import time
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional
from dotenv import load_dotenv
from supabase import create_client, Client
import requests
from pathlib import Path
from dateutil import parser as dateutil_parser
import json

# --- Configurable Supabase table name (case-sensitive, must match your actual table) ---
SUPABASE_TABLE_NAME = "price_data"  # Change this to match your actual table name exactly

# --- Load environment variables ---
load_dotenv(Path(__file__).parent.parent / 'config.env')

SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')
TWELVE_DATA_API_KEY = os.getenv('TWELVE_DATA_API_KEY')

# Debug: Print Supabase URL and Key (mask key for security)
print(f"SUPABASE_URL: {SUPABASE_URL}")
if SUPABASE_KEY and len(SUPABASE_KEY) >= 16:
    print(f"SUPABASE_KEY: {SUPABASE_KEY[:8]}...{SUPABASE_KEY[-8:]}")
elif SUPABASE_KEY:
    print("SUPABASE_KEY is set")
else:
    print("SUPABASE_KEY is None! Check your environment variables.")

# --- Configure logging ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger(__name__)

# --- Initialize Supabase client ---
if not SUPABASE_URL or not SUPABASE_KEY:
    logger.error("CRITICAL: SUPABASE_URL or SUPABASE_KEY environment variable is not set! Check GitHub Actions Secrets or config.env.")
    supabase = None
else:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# --- Forex pairs and intervals ---
FOREX_PAIRS = [
    'EUR/USD', 'GBP/USD', 'USD/JPY', 'USD/CHF', 'AUD/USD', 'USD/CAD', 'NZD/USD',
    'EUR/GBP', 'EUR/JPY', 'GBP/JPY', 'CHF/JPY', 'EUR/CHF', 'AUD/JPY', 'CAD/JPY',
    'NZD/JPY', 'GBP/CHF', 'AUD/CHF', 'CAD/CHF', 'NZD/CHF', 'EUR/AUD', 'GBP/AUD',
    'AUD/CAD', 'NZD/CAD', 'EUR/CAD', 'GBP/CAD', 'EUR/NZD', 'GBP/NZD', 'AUD/NZD'
]
INTERVALS = ['1h', '4h', '1day']
TWELVE_DATA_BASE_URL = "https://api.twelvedata.com/time_series"
RATE_LIMIT_DELAY = 8.5  # seconds between API calls (safely under Twelve Data 8 calls/min limit)

# --- Get latest candle datetime from Supabase ---
def get_latest_candle_datetime(pair: str, interval: str) -> Optional[datetime]:
    try:
        result = supabase.table(SUPABASE_TABLE_NAME) \
            .select('datetime') \
            .eq('pair', pair) \
            .eq('interval', interval) \
            .order('datetime', desc=True) \
            .limit(1) \
            .execute()
        if result.data and len(result.data) > 0:
            dt = dateutil_parser.parse(result.data[0]['datetime'])
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            else:
                dt = dt.astimezone(timezone.utc)
            return dt
        return None
    except Exception as e:
        logger.error(f"Error fetching latest candle datetime for {pair} {interval}: {e}")
        return None

# --- Fetch new candles from Twelve Data API ---
def fetch_new_candles(pair: str, interval: str, start_dt: Optional[datetime], retries: int = 2) -> List[Dict]:
    params = {
        'symbol': pair,
        'interval': interval,
        'apikey': TWELVE_DATA_API_KEY,
        'format': 'JSON',
        'order': 'ASC',  # get oldest first
    }
    if start_dt:
        # Add 1 second to avoid overlap with last stored candle
        params['start_date'] = (start_dt + timedelta(seconds=1)).strftime('%Y-%m-%d %H:%M:%S')
    
    for attempt in range(retries + 1):
        try:
            logger.info(f"Fetching new candles for {pair} ({interval}) from {params.get('start_date', 'beginning')} to now...")
            response = requests.get(TWELVE_DATA_BASE_URL, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            if isinstance(data, dict) and data.get('status') == 'error':
                msg = data.get('message', '')
                code = data.get('code')
                if code == 429 or 'API credits' in msg or 'rate limit' in msg.lower():
                    logger.warning(f"⚠️ Twelve Data rate limit hit for {pair} ({interval}). Sleeping 60s to reset credits window... (Attempt {attempt+1}/{retries+1})")
                    time.sleep(60)
                    continue
                else:
                    logger.error(f"API Error for {pair} ({interval}): {msg}")
                    return []
            if 'values' not in data:
                logger.info(f"No new data returned for {pair} ({interval})")
                return []
            candles = []
            for candle in data['values']:
                try:
                    dt = dateutil_parser.parse(candle['datetime'])
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    else:
                        dt = dt.astimezone(timezone.utc)
                    candles.append({
                        'pair': pair,
                        'interval': interval,
                        'datetime': dt,
                        'open': float(candle['open']),
                        'high': float(candle['high']),
                        'low': float(candle['low']),
                        'close': float(candle['close']),
                        'volume': float(candle.get('volume', 0))
                    })
                except Exception as e:
                    logger.warning(f"Error parsing candle for {pair} ({interval}): {e}")
            return candles
        except Exception as e:
            logger.error(f"Error fetching candles for {pair} ({interval}): {e}")
            if attempt < retries:
                logger.info("Retrying in 10s...")
                time.sleep(10)
            else:
                return []
    return []

# --- Deduplicate: filter out candles already in Supabase ---
def filter_new_candles(pair: str, interval: str, candles: List[Dict]) -> List[Dict]:
    if not candles:
        return []
    min_dt = min(c['datetime'] for c in candles)
    max_dt = max(c['datetime'] for c in candles)
    try:
        result = supabase.table(SUPABASE_TABLE_NAME) \
            .select('datetime') \
            .eq('pair', pair) \
            .eq('interval', interval) \
            .gte('datetime', min_dt.isoformat()) \
            .lte('datetime', max_dt.isoformat()) \
            .execute()
        existing = set(dateutil_parser.parse(row['datetime']).replace(tzinfo=timezone.utc) for row in result.data)
        new_candles = [c for c in candles if c['datetime'].replace(tzinfo=timezone.utc) not in existing]
        return new_candles
    except Exception as e:
        logger.error(f"Error checking for duplicates for {pair} {interval}: {e}")
        return candles  # fallback: try to insert all

# --- Insert new candles into Supabase ---
def insert_candles(candles: List[Dict]) -> int:
    """
    Insert a list of new candle dicts into Supabase using supabase-py standard insert method.
    Returns the number of candles inserted.
    """
    if not candles:
        return 0
    try:
        new_rows = [{
            'pair': c['pair'],
            'interval': c['interval'],
            'datetime': c['datetime'].isoformat(),
            'open': c['open'],
            'high': c['high'],
            'low': c['low'],
            'close': c['close'],
            'volume': c['volume']
        } for c in candles]
        logger.info(f"Inserting into Supabase table: {SUPABASE_TABLE_NAME}")
        response = supabase.table(SUPABASE_TABLE_NAME).insert(new_rows).execute()
        # Debug: Print the raw response from Supabase
        print(f"Supabase insert response: {response}")
        inserted_count = len(response.data) if hasattr(response, 'data') and response.data else 0
        logger.info(f"Inserted {inserted_count} new candles into {SUPABASE_TABLE_NAME}.")
        return inserted_count
    except Exception as e:
        logger.error(f"Error inserting candles: {e}")
        return 0

# --- Main fetch/store loop ---
def fetch_and_store_all():
    if not supabase:
        logger.error("Supabase client is not initialized. Please ensure SUPABASE_URL and SUPABASE_KEY are set.")
        if os.getenv('GITHUB_ACTIONS') == 'true':
            raise ValueError("❌ GITHUB ACTION ERROR: SUPABASE_URL or SUPABASE_KEY secret is missing in GitHub Actions Secrets!")
        return
    for pair in FOREX_PAIRS:
        for interval in INTERVALS:
            try:
                logger.info(f"Checking {pair} {interval}...")
                latest_dt = get_latest_candle_datetime(pair, interval)
                logger.info(f"Latest datetime in DB: {latest_dt}")
                candles = fetch_new_candles(pair, interval, latest_dt)
                logger.info(f"Fetched {len(candles)} new candles from API.")
                new_candles = filter_new_candles(pair, interval, candles)
                logger.info(f"{len(new_candles)} new candles to insert after deduplication.")
                if new_candles:
                    inserted = insert_candles(new_candles)
                    logger.info(f"Inserted {inserted} new candles for {pair} {interval}.")
                else:
                    logger.info(f"No new candles to insert for {pair} {interval}.")
            except Exception as e:
                logger.error(f"Error processing {pair} {interval}: {e}")
            time.sleep(RATE_LIMIT_DELAY)

# Compatibility alias for legacy imports
fetch_and_store_all_pairs = fetch_and_store_all

if __name__ == "__main__":
    fetch_and_store_all()
    logger.info("Done fetching and storing all pairs.")
