#!/usr/bin/env python3
"""
Test Pulse Analysis Data Fetching

This script tests the Pulse Analysis data fetching functionality
with a small subset of data to verify everything works correctly.

Usage:
    python test_pulse_fetch.py
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

def test_pulse_fetch():
    """Test Pulse Analysis data fetching with a small subset"""
    print("🧪 Testing Pulse Analysis Data Fetching")
    print("=" * 50)
    
    try:
        # First, ensure the pulse_scores table exists
        print("Checking if pulse_scores table exists...")
        from create_pulse_table import check_table_exists, create_pulse_scores_table
        
        if not check_table_exists():
            print("Creating pulse_scores table...")
            if not create_pulse_scores_table():
                print("❌ Failed to create pulse_scores table")
                return False
        else:
            print("✅ pulse_scores table exists")
        
        from scheduler.fetch_prices import (
            fetch_pulse_price_data,
            store_pulse_data_in_supabase,
            cleanup_old_pulse_intervals,
            FOREX_PAIRS,
            PULSE_INTERVALS
        )
        
        # Test with just 2 pairs and 1 interval to keep it quick
        test_pairs = ['EUR/USD', 'GBP/USD']
        test_intervals = ['1day']  # Changed to only test 1day
        
        print(f"Testing with {len(test_pairs)} pairs and {len(test_intervals)} interval(s)")
        print(f"Pairs: {', '.join(test_pairs)}")
        print(f"Intervals: {', '.join(test_intervals)}")
        print()
        
        results = {}
        
        for pair in test_pairs:
            for interval in test_intervals:
                print(f"Testing {pair} ({interval})...")
                
                # Test fetch
                candles = fetch_pulse_price_data(pair, interval, lookback_days=7)
                
                if candles:
                    print(f"  ✅ Fetched {len(candles)} candles")
                    
                    # Test store
                    success = store_pulse_data_in_supabase(pair, interval, candles)
                    if success:
                        print(f"  ✅ Stored {len(candles)} candles in pulse_scores table")
                        results[f"{pair}_{interval}"] = True
                    else:
                        print(f"  ❌ Failed to store candles")
                        results[f"{pair}_{interval}"] = False
                else:
                    print(f"  ❌ No candles fetched")
                    results[f"{pair}_{interval}"] = False
        
        # Test cleanup function
        print("\nTesting cleanup function...")
        cleanup_success = cleanup_old_pulse_intervals()
        if cleanup_success:
            print("  ✅ Cleanup function works")
        else:
            print("  ❌ Cleanup function failed")
        
        # Display results
        print("\n" + "="*50)
        print("📊 Test Results:")
        print("="*50)
        
        successful = 0
        for pair_interval, success in results.items():
            status = "✅" if success else "❌"
            print(f"{status} {pair_interval}")
            if success:
                successful += 1
        
        print(f"\nSummary: {successful}/{len(results)} tests passed")
        
        if successful == len(results):
            print("\n🎉 All tests passed! Pulse Analysis data fetching is working correctly.")
            print("\nYou can now:")
            print("1. Run the full initial load: python run_pulse_initial.py")
            print("2. Start the dashboard: python app.py")
            print("3. Data will be updated automatically every 6 hours")
            return True
        else:
            print("\n❌ Some tests failed. Please check the errors above.")
            return False
            
    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        return False

def main():
    """Main function"""
    # Check environment
    required_vars = ['TWELVE_DATA_API_KEY', 'SUPABASE_URL', 'SUPABASE_KEY']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing environment variables: {', '.join(missing_vars)}")
        print("Please check your config.env file")
        sys.exit(1)
    
    # Run test
    success = test_pulse_fetch()
    
    if success:
        print("\n✅ Test completed successfully!")
        sys.exit(0)
    else:
        print("\n❌ Test failed.")
        sys.exit(1)

if __name__ == "__main__":
    main() 