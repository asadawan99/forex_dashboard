#!/usr/bin/env python3
"""
Small test script for the price fetcher (3 pairs to avoid rate limits)
"""
import os
import sys
from datetime import datetime, timedelta
import requests
import time

# Add current directory to path
sys.path.append('.')

# Twelve Data API configuration
TWELVE_DATA_API_KEY = "bbd391a95b6946799ae05835ef1a3b17"
TWELVE_DATA_BASE_URL = "https://api.twelvedata.com/time_series"

# Test with just 3 major pairs to avoid rate limits
TEST_PAIRS = ['EUR/USD', 'GBP/USD', 'USD/JPY']

def test_fetch_single_pair(pair="EUR/USD", interval="4h", lookback_days=1):
    """Test fetching data for a single pair"""
    print(f"Testing fetch for {pair} ({interval}, {lookback_days} days)...")
    
    try:
        # Calculate dates
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=lookback_days)
        
        # Prepare API request
        params = {
            'symbol': pair,
            'interval': interval,
            'apikey': TWELVE_DATA_API_KEY,
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
            'format': 'JSON'
        }
        
        print(f"Making API request to Twelve Data...")
        response = requests.get(TWELVE_DATA_BASE_URL, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        if 'status' in data and data['status'] == 'error':
            print(f"❌ API Error: {data.get('message', 'Unknown error')}")
            return False
        
        if 'values' not in data:
            print(f"❌ No data returned for {pair}")
            return False
        
        # Process the data
        candles = []
        for candle in data['values']:
            try:
                candle_data = {
                    'datetime': candle['datetime'],
                    'open': float(candle['open']),
                    'high': float(candle['high']),
                    'low': float(candle['low']),
                    'close': float(candle['close']),
                    'volume': float(candle.get('volume', 0))  # Handle missing volume
                }
                candles.append(candle_data)
            except (KeyError, ValueError) as e:
                print(f"Warning: Error processing candle data: {e}")
                continue
        
        print(f"✅ Successfully fetched {len(candles)} candles for {pair}")
        
        # Show sample data
        if candles:
            print(f"\nSample data for {pair}:")
            print(f"Latest candle: {candles[0]}")
            print(f"Oldest candle: {candles[-1]}")
        
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Request error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_small_batch():
    """Test fetching for just 3 pairs with delays"""
    print(f"Testing fetch for {len(TEST_PAIRS)} pairs (small batch)...")
    print("=" * 50)
    
    results = {}
    for i, pair in enumerate(TEST_PAIRS):
        success = test_fetch_single_pair(pair, "4h", 1)
        results[pair] = success
        
        # Add delay between requests to avoid rate limits
        if i < len(TEST_PAIRS) - 1:
            print("Waiting 10 seconds before next request...")
            time.sleep(10)
        
        print("-" * 30)
    
    # Summary
    successful = sum(1 for success in results.values() if success)
    total = len(results)
    print(f"\n📊 SUMMARY:")
    print(f"✅ Successful: {successful}/{total} pairs")
    print(f"❌ Failed: {total - successful}/{total} pairs")
    
    if successful == total:
        print("🎉 All pairs fetched successfully!")
    else:
        failed_pairs = [pair for pair, success in results.items() if not success]
        print(f"Failed pairs: {', '.join(failed_pairs)}")

if __name__ == "__main__":
    print("🧪 Testing Twelve Data API Price Fetcher (Small Batch)")
    print("=" * 50)
    
    test_small_batch()
    
    print("\n✅ Test completed!")
    print("\n💡 Next steps:")
    print("1. Set up your .env file with Supabase credentials")
    print("2. Create the price_data table in Supabase")
    print("3. Run the full fetcher with proper rate limiting") 