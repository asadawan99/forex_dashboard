import os
import logging
from datetime import datetime, timedelta, timezone
import pandas as pd
import numpy as np
from dotenv import load_dotenv
from supabase import create_client, Client
from pathlib import Path

# --- Config ---
CURRENCIES = ['USD', 'EUR', 'JPY', 'GBP', 'AUD', 'CAD', 'CHF', 'NZD']
TIMEFRAMES = ['1h', '4h', '1day']
CSI_LOOKBACK = 50  # Lookback period for normalization (as in reference)
BATCH_SIZE = 50
CSI_TABLE_NAME = "csi_data"
PRICE_TABLE_NAME = "price_data"

# Use the correct 28 forex pairs (same as fetch_prices.py)
FOREX_PAIRS = [
    'EUR/USD', 'GBP/USD', 'USD/JPY', 'USD/CHF', 'AUD/USD', 'USD/CAD', 'NZD/USD',
    'EUR/GBP', 'EUR/JPY', 'GBP/JPY', 'CHF/JPY', 'EUR/CHF', 'AUD/JPY', 'CAD/JPY',
    'NZD/JPY', 'GBP/CHF', 'AUD/CHF', 'CAD/CHF', 'NZD/CHF', 'EUR/AUD', 'GBP/AUD',
    'AUD/CAD', 'NZD/CAD', 'EUR/CAD', 'GBP/CAD', 'EUR/NZD', 'GBP/NZD', 'AUD/NZD'
]

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
load_dotenv(Path(__file__).parent.parent / 'config.env')

SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')
if not SUPABASE_URL or not SUPABASE_KEY:
    logger.error("CRITICAL: SUPABASE_URL or SUPABASE_KEY environment variable is not set! Check GitHub Actions Secrets or config.env.")
    supabase = None
else:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# --- DB helpers ---
def fetch_price_data(pair, interval, since=None):
    if not supabase:
        logger.error("Supabase client is not initialized.")
        return pd.DataFrame()
    query = supabase.table(PRICE_TABLE_NAME).select('datetime, close').eq('pair', pair).eq('interval', interval)
    if since:
        query = query.gte('datetime', since.isoformat())
    query = query.order('datetime', desc=False)
    result = query.execute()
    data = result.data if hasattr(result, 'data') else result.get('data', [])
    if not data:
        return pd.DataFrame()
    df = pd.DataFrame(data)
    if not df.empty:
        df['datetime'] = pd.to_datetime(df['datetime'], utc=True)
    return df

def upsert_csi(df):
    if df.empty or not supabase:
        return
    try:
        # Supabase upsert: must match unique constraint (currency, csi_timestamp, timeframe)
        # Use 'strength' column name to match database schema
        records = df[['currency', 'csi_timestamp', 'timeframe', 'strength']].to_dict(orient='records')
        # Convert numpy types to native Python types for JSON serialization
        for rec in records:
            rec['strength'] = float(rec['strength']) if rec['strength'] is not None else None
            rec['csi_timestamp'] = pd.to_datetime(rec['csi_timestamp']).isoformat()
        # Upsert in batches
        for i in range(0, len(records), BATCH_SIZE):
            batch = records[i:i+BATCH_SIZE]
            response = supabase.table(CSI_TABLE_NAME).upsert(batch, on_conflict="currency,csi_timestamp,timeframe").execute()
            logger.info(f"Upserted {len(batch)} CSI rows.")
    except Exception as e:
        logger.error(f"Error upserting CSI data: {e}")

def cleanup_old_csi_data(interval, max_points=500):
    """
    Clean up old CSI data to keep only the most recent max_points per timeframe.
    This helps maintain database performance and storage efficiency.
    """
    try:
        # Get all CSI data for this timeframe, ordered by timestamp
        result = supabase.table(CSI_TABLE_NAME) \
            .select('id,csi_timestamp') \
            .eq('timeframe', interval) \
            .order('csi_timestamp', desc=True) \
            .execute()
        
        if not result.data:
            logger.info(f"No CSI data found for {interval} to cleanup")
            return
        
        # If we have more than max_points, delete the oldest ones
        if len(result.data) > max_points:
            # Get the timestamps to keep (most recent max_points)
            timestamps_to_keep = set()
            for i, row in enumerate(result.data[:max_points]):
                timestamps_to_keep.add(row['csi_timestamp'])
            
            # Delete records that are not in the timestamps_to_keep
            delete_result = supabase.table(CSI_TABLE_NAME) \
                .delete() \
                .eq('timeframe', interval) \
                .not_.in_('csi_timestamp', list(timestamps_to_keep)) \
                .execute()
            
            deleted_count = len(delete_result.data) if delete_result.data else 0
            logger.info(f"Cleaned up {deleted_count} old CSI records for {interval} timeframe")
        else:
            logger.info(f"No cleanup needed for {interval} timeframe (has {len(result.data)} records)")
            
    except Exception as e:
        logger.error(f"Error cleaning up old CSI data for {interval}: {e}")

# --- Main logic ---
def load_all_price_data(interval, days=30):
    all_dfs = {}
    since = datetime.utcnow() - timedelta(days=days)
    logger.info(f"Loading {interval} data for {len(FOREX_PAIRS)} pairs for CSI calculation from Supabase...")
    for pair in FOREX_PAIRS:
        try:
            df = fetch_price_data(pair, interval, since)
            if df is not None and not df.empty:
                all_dfs[pair] = df.set_index('datetime')['close']
            else:
                logger.warning(f"No {interval} data found in Supabase for CSI pair {pair}.")
        except Exception as e:
            logger.warning(f"Could not load data from Supabase for CSI pair {pair}: {e}")
    if not all_dfs:
        logger.error(f"No price data could be loaded for any CSI pairs for interval {interval}. Aborting CSI calculation.")
        return pd.DataFrame()
    combined_df = pd.concat(all_dfs, axis=1)
    combined_df.sort_index(inplace=True)
    combined_df.ffill(inplace=True)
    return combined_df

def calculate_and_save_csi(interval='4h'):
    """
    Calculates the Currency Strength Index (CSI) for all major currencies
    for a given interval and saves the data to the database.
    Aligned with reference script logic.
    """
    price_data = load_all_price_data(interval=interval)
    if price_data.empty:
        return

    # Limit to most recent 500 data points per timeframe to keep database manageable
    if len(price_data) > 500:
        price_data = price_data.tail(500)
        logger.info(f"Limited to most recent 500 data points for {interval} timeframe")

    pct_change = price_data.pct_change()

    raw_strength = pd.DataFrame(index=price_data.index)
    for currency in CURRENCIES:
        strength_series = pd.Series(0.0, index=price_data.index)
        for pair in price_data.columns:
            if not isinstance(pair, str) or '/' not in pair: continue
            base, quote = pair.split('/')
            if base == currency:
                strength_series += pct_change[pair]
            elif quote == currency:
                strength_series -= pct_change[pair]
        raw_strength[currency] = strength_series

    # NO SMOOTHING - use raw strength directly as in reference script
    rolling_min = raw_strength.rolling(window=CSI_LOOKBACK, min_periods=1).min()
    rolling_max = raw_strength.rolling(window=CSI_LOOKBACK, min_periods=1).max()
    rolling_range = rolling_max - rolling_min
    
    csi_df = ((raw_strength - rolling_min) / rolling_range.replace(0, np.nan)) * 100
    # Explicitly fill NA with 50, convert to float, and opt-in to future behavior
    csi_df = csi_df.fillna(50).astype(float)

    # Melt the wide DataFrame into a long format for database storage
    csi_df.reset_index(inplace=True)
    csi_df.rename(columns={'index': 'datetime'}, inplace=True)

    df_long = csi_df.melt(
        id_vars=['datetime'],
        value_vars=CURRENCIES,
        var_name='currency',
        value_name='strength'
    )
    df_long.dropna(inplace=True)
    df_long['timeframe'] = interval

    if df_long.empty:
        logger.info(f"No new CSI data to store for interval {interval}.")
        return
    
    # Ensure that the timestamp column is timezone-aware (UTC) before storing it
    df_long['datetime'] = pd.to_datetime(df_long['datetime'], utc=True)
    df_long.rename(columns={'datetime': 'csi_timestamp'}, inplace=True)

    # Upsert to database
    upsert_csi(df_long)
    logger.info(f"✅ Successfully stored/updated {len(df_long)} CSI data points for interval {interval} in the database.")
    
    # Clean up old data to maintain max 500 points per timeframe
    cleanup_old_csi_data(interval, max_points=500)

def main():
    for interval in TIMEFRAMES:
        logger.info(f"=== Processing interval: {interval} ===")
        calculate_and_save_csi(interval)

if __name__ == "__main__":
    main() 