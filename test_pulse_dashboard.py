#!/usr/bin/env python3
"""
Test script for Pulse Dashboard data fetching functions
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

def test_pulse_dashboard_functions():
    """Test the pulse dashboard data fetching functions"""
    
    # Import the functions from pulse_page
    try:
        from dash_app.pulse_page import (
            init_supabase,
            fetch_real_detailed_results,
            fetch_real_summary,
            fetch_real_best_pairs,
            fetch_all_timeframes_data
        )
    except ImportError as e:
        print(f"Error importing functions: {e}")
        return
    
    print("🧪 Testing Pulse Dashboard Functions")
    print("=" * 50)
    
    # Test Supabase initialization
    print("1. Testing Supabase initialization...")
    if init_supabase():
        print("✅ Supabase client initialized successfully")
    else:
        print("❌ Failed to initialize Supabase client")
        return
    
    # Test fetching all timeframes data
    print("\n2. Testing fetch_all_timeframes_data()...")
    all_timeframes_data = fetch_all_timeframes_data()
    if all_timeframes_data:
        print(f"✅ Successfully fetched data for {len(all_timeframes_data)} timeframes:")
        for timeframe, records in all_timeframes_data.items():
            print(f"   - {timeframe}: {len(records)} records")
    else:
        print("❌ No data found for all timeframes")
    
    # Test fetching data for each timeframe
    timeframes = ['1h', '4h', '1day']
    for timeframe in timeframes:
        print(f"\n3. Testing {timeframe} timeframe...")
        
        # Test detailed results
        detailed_results = fetch_real_detailed_results(timeframe)
        if detailed_results:
            print(f"   ✅ Detailed results: {len(detailed_results)} records")
        else:
            print(f"   ❌ No detailed results for {timeframe}")
        
        # Test summary
        summary = fetch_real_summary(timeframe)
        if summary:
            print(f"   ✅ Summary: {len(summary)} currencies")
        else:
            print(f"   ❌ No summary for {timeframe}")
        
        # Test best pairs
        best_pairs = fetch_real_best_pairs(timeframe)
        if best_pairs:
            print(f"   ✅ Best pairs: {len(best_pairs)} pairs")
        else:
            print(f"   ❌ No best pairs for {timeframe}")
    
    print("\n🎉 Pulse Dashboard testing completed!")

if __name__ == "__main__":
    test_pulse_dashboard_functions() 