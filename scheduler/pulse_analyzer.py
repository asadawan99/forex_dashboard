#!/usr/bin/env python3
"""
Pulse Analysis Scoring Logic (One row per pair+timeframe, always up-to-date)

- For each of 3 timeframes ("1h", "4h", "1day") and all 28 major forex pairs:
    - Fetch OHLCV data from price_data
    - Sort by datetime
    - Calculate SMA20 and SMA50 on close prices
    - Determine trend (Bullish if SMA20 > SMA50, else Bearish)
    - Assign scores (Bullish: Base +1, Quote -1; Bearish: Base -1, Quote +1)
    - Delete any existing pulse_scores row for that pair+timeframe
    - Insert exactly one new row with the latest analysis result and timestamp
- Uses supabase-py for all DB operations
- Loads config from config.env
- Includes clear logging/print statements
- Modular, well-commented, ready to run in the existing project
"""

import os
import pandas as pd
from datetime import datetime, timezone
from dotenv import load_dotenv
from pathlib import Path
import logging

# Load environment variables from config.env
load_dotenv(Path(__file__).parent.parent / 'config.env')
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# List of 28 major forex pairs
FOREX_PAIRS = [
    'EUR/USD', 'GBP/USD', 'USD/JPY', 'USD/CHF', 'AUD/USD', 'USD/CAD', 'NZD/USD',
    'EUR/GBP', 'EUR/JPY', 'GBP/JPY', 'CHF/JPY', 'EUR/CHF', 'AUD/JPY', 'CAD/JPY',
    'NZD/JPY', 'GBP/CHF', 'AUD/CHF', 'CAD/CHF', 'NZD/CHF', 'EUR/AUD', 'GBP/AUD',
    'AUD/CAD', 'NZD/CAD', 'EUR/CAD', 'GBP/CAD', 'EUR/NZD', 'GBP/NZD', 'AUD/NZD'
]
TIMEFRAMES = ['1h', '4h', '1day']

# Initialize Supabase client
supabase = None

def init_supabase():
    global supabase
    try:
        from supabase import create_client
        if not SUPABASE_URL or not SUPABASE_KEY:
            logger.error("Missing Supabase credentials in config.env")
            return False
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        logger.info("Supabase client initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Error initializing Supabase client: {e}")
        return False

def fetch_ohlcv_data(pair, timeframe):
    """
    Fetch OHLCV data for a given pair and timeframe from price_data table.
    Returns a pandas DataFrame sorted by datetime (ascending), or None if not enough data.
    """
    if not supabase:
        logger.error("Supabase client not initialized.")
        return None
    try:
        # Fetch all available data (no limit)
        result = supabase.table('price_data') \
            .select('*') \
            .eq('pair', pair) \
            .eq('interval', timeframe) \
            .order('datetime', desc=False) \
            .execute()
        data = result.data
        if not data or len(data) < 5:
            logger.warning(f"Not enough data for {pair} {timeframe} (need at least 5, got {len(data) if data else 0})")
            return None
        df = pd.DataFrame(data)
        df['datetime'] = pd.to_datetime(df['datetime'])
        df = df.sort_values('datetime')
        return df
    except Exception as e:
        logger.error(f"Error fetching OHLCV for {pair} {timeframe}: {e}")
        return None

def calculate_sma_trend(df):
    """
    Calculate SMA20 and SMA50 on close prices. Return direction (Bullish/Bearish).
    """
    try:
        w20 = min(20, len(df))
        w50 = min(50, len(df))
        df['sma20'] = df['close'].rolling(window=w20, min_periods=1).mean()
        df['sma50'] = df['close'].rolling(window=w50, min_periods=1).mean()
        sma20 = df['sma20'].iloc[-1]
        sma50 = df['sma50'].iloc[-1]
        direction = 'Bullish' if sma20 >= sma50 else 'Bearish'
        return direction, sma20, sma50
    except Exception as e:
        logger.error(f"Error calculating SMA trend: {e}")
        return 'Bearish', 0, 0

def assign_scores(direction):
    """
    Assign scores based on trend direction.
    Bullish: Base +1, Quote -1; Bearish: Base -1, Quote +1
    """
    if direction == 'Bullish':
        return 1, -1
    else:
        return -1, 1

def delete_existing_pulse_score(pair, timeframe):
    """
    Delete any existing pulse_scores row for this pair+timeframe (case/whitespace-insensitive).
    """
    try:
        norm_pair = pair.strip().upper()
        norm_timeframe = timeframe.strip().lower()
        del_result = supabase.table('pulse_scores') \
            .delete() \
            .ilike('pair', norm_pair) \
            .ilike('timeframe', norm_timeframe) \
            .execute()
        deleted_count = getattr(del_result, 'count', None)
        logger.info(f"Deleted old pulse_score(s) for {norm_pair} {norm_timeframe}. Rows deleted: {deleted_count if deleted_count is not None else 'unknown'}.")
    except Exception as e:
        logger.error(f"Error deleting old pulse_score for {pair} {timeframe}: {e}")

def insert_new_pulse_score(pair, timeframe, direction, base_currency, base_score, quote_currency, quote_score, score):
    """
    Insert a new pulse_scores row for this pair+timeframe. After insert, check for duplicates.
    """
    try:
        norm_pair = pair.strip().upper()
        norm_timeframe = timeframe.strip().lower()
        data = {
            'pair': norm_pair,
            'timeframe': norm_timeframe,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'direction': direction,
            'base_currency': base_currency,
            'base_score': base_score,
            'quote_currency': quote_currency,
            'quote_score': quote_score,
            'score': score
        }
        supabase.table('pulse_scores').insert(data).execute()
        logger.info(f"Inserted new pulse_score for {norm_pair} {norm_timeframe}: {direction} (Base: {base_score}, Quote: {quote_score})")
        # Check for duplicates
        dup_result = supabase.table('pulse_scores') \
            .select('id') \
            .eq('pair', norm_pair) \
            .eq('timeframe', norm_timeframe) \
            .execute()
        if dup_result.data and len(dup_result.data) > 1:
            logger.warning(f"DUPLICATE WARNING: {len(dup_result.data)} rows exist for {norm_pair} {norm_timeframe} after insert!")
    except Exception as e:
        logger.error(f"Error inserting new pulse_score for {pair} {timeframe}: {e}")

def run_pulse_analysis(target_timeframe=None):
    """
    Master function: Loops over all timeframes and pairs, orchestrates the process.
    Ensures pulse_scores table has exactly one row per pair+timeframe.
    """
    if not init_supabase():
        logger.error("Supabase initialization failed. Exiting analysis.")
        if os.getenv('GITHUB_ACTIONS') == 'true':
            raise ValueError("❌ GITHUB ACTION ERROR: SUPABASE_URL or SUPABASE_KEY secret is missing in GitHub Actions Secrets!")
        return {"successful": 0, "total_pairs": 0}
    
    tfs = [target_timeframe] if target_timeframe and target_timeframe in TIMEFRAMES else TIMEFRAMES
    total = len(FOREX_PAIRS) * len(tfs)
    count = 0
    successful_count = 0
    for timeframe in tfs:
        logger.info(f"\n=== Running Pulse Analysis for timeframe: {timeframe} ===")
        for pair in FOREX_PAIRS:
            count += 1
            logger.info(f"({count}/{total}) Analyzing {pair} {timeframe}...")
            try:
                df = fetch_ohlcv_data(pair, timeframe)
                if df is None:
                    logger.warning(f"Skipping {pair} {timeframe} (insufficient data)")
                    continue
                direction, sma20, sma50 = calculate_sma_trend(df)
                base_currency, quote_currency = pair.split('/')
                base_score, quote_score = assign_scores(direction)
                score = (base_score + quote_score) / 2
                delete_existing_pulse_score(pair, timeframe)
                insert_new_pulse_score(pair, timeframe, direction, base_currency, base_score, quote_currency, quote_score, score)
                successful_count += 1
            except Exception as pair_err:
                logger.error(f"Error analyzing {pair} {timeframe}: {pair_err}")
    logger.info("\nPulse Analysis complete. pulse_scores now contains only the latest results for all pairs and timeframes.")
    return {"successful": successful_count, "total_pairs": total}

if __name__ == "__main__":
    run_pulse_analysis() 