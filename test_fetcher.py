#!/usr/bin/env python3
"""
Simple test script for the price fetcher
"""
import os
import sys
from datetime import datetime, timedelta
import requests

# Add current directory to path
sys.path.append('.')

# Twelve Data API configuration
TWELVE_DATA_API_KEY = "bbd391a95b6946799ae05835ef1a3b17"
TWELVE_DATA_BASE_URL = "https://api.twelvedata.com/time_series"

# Major forex pairs (28 pairs)
FOREX_PAIRS = [
    'EUR/USD', 'GBP/USD', 'USD/JPY', 'USD/CHF', 'AUD/USD', 'USD/CAD', 'NZD/USD',
    'EUR/GBP', 'EUR/JPY', 'GBP/JPY', 'CHF/JPY', 'EUR/CHF', 'AUD/JPY', 'CAD/JPY',
    'NZD/JPY', 'GBP/CHF', 'AUD/CHF', 'CAD/CHF', 'NZD/CHF', 'EUR/AUD', 'GBP/AUD',
    'AUD/CAD', 'NZD/CAD', 'EUR/CAD', 'GBP/CAD', 'EUR/NZD', 'GBP/NZD', 'AUD/NZD'
]

def test_fetch_single_pair(pair="EUR/USD", interval="4h", lookback_days=7):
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
                    'volume': float(candle['volume'])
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

def test_all_pairs():
    """Test fetching for all pairs"""
    print(f"Testing fetch for all {len(FOREX_PAIRS)} pairs...")
    print("=" * 50)
    
    results = {}
    for pair in FOREX_PAIRS:
        success = test_fetch_single_pair(pair, "4h", 1)  # Just 1 day for testing
        results[pair] = success
        print("-" * 30)
    
    # Summary
    successful = sum(1 for success in results.values() if success)
    total = len(results)
    print(f"\n📊 SUMMARY:")
    print(f"✅ Successful: {successful}/{total} pairs")
    print(f"❌ Failed: {total - successful}/{total} pairs")
    
    if successful < total:
        failed_pairs = [pair for pair, success in results.items() if not success]
        print(f"Failed pairs: {', '.join(failed_pairs)}")

if __name__ == "__main__":
    print("🧪 Testing Twelve Data API Price Fetcher")
    print("=" * 50)
    
    # Test single pair first
    print("\n1. Testing single pair (EUR/USD):")
    test_fetch_single_pair("EUR/USD", "4h", 7)
    
    # Test all pairs
    print("\n2. Testing all pairs:")
    test_all_pairs()
    
    print("\n✅ Test completed!") 