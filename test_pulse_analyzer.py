#!/usr/bin/env python3
"""
Test Pulse Analysis Module

This script tests the Pulse Analysis scoring logic with a small subset
to verify everything works correctly before running the full analysis.

Usage:
    python test_pulse_analyzer.py
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

def test_pulse_analyzer():
    """Test the Pulse Analysis module with a small subset"""
    print("🧪 Testing Pulse Analysis Module")
    print("=" * 50)
    
    try:
        # Import the Pulse Analysis module
        from scheduler.pulse_analyzer import (
            init_supabase,
            create_pulse_scores_table,
            analyze_pair,
            FOREX_PAIRS,
            SUPPORTED_TIMEFRAMES
        )
        
        # Initialize Supabase
        print("Initializing Supabase connection...")
        if not init_supabase():
            print("❌ Failed to initialize Supabase")
            return False
        print("✅ Supabase connected")
        
        # Check if pulse_scores table exists
        from scheduler.pulse_analyzer import check_pulse_scores_table_exists
        
        print("Checking pulse_scores table...")
        if not check_pulse_scores_table_exists():
            print("Creating pulse_scores table...")
            if not create_pulse_scores_table():
                print("❌ Failed to create pulse_scores table")
                print("Please create it manually using create_pulse_scores_table.sql")
                return False
            print("✅ pulse_scores table created")
        else:
            print("✅ pulse_scores table already exists")
        
        # Test with just 2 pairs and 1 timeframe to keep it quick
        test_pairs = ['EUR/USD', 'GBP/USD']
        test_timeframe = '1h'
        
        print(f"\nTesting with {len(test_pairs)} pairs and {test_timeframe} timeframe")
        print(f"Pairs: {', '.join(test_pairs)}")
        print()
        
        results = []
        
        for pair in test_pairs:
            print(f"Testing {pair} ({test_timeframe})...")
            
            # Test analysis
            result = analyze_pair(pair, test_timeframe)
            
            if result:
                print(f"  ✅ Analysis successful")
                print(f"     Trend: {result['trend']}")
                print(f"     Base: {result['base_currency']} ({result['base_score']})")
                print(f"     Quote: {result['quote_currency']} ({result['quote_score']})")
                results.append(result)
            else:
                print(f"  ❌ Analysis failed")
        
        # Display results
        print("\n" + "="*50)
        print("📊 Test Results:")
        print("="*50)
        
        successful = len(results)
        total = len(test_pairs)
        
        for result in results:
            status = "✅"
            print(f"{status} {result['pair']}: {result['trend']} "
                  f"({result['base_currency']}: {result['base_score']}, "
                  f"{result['quote_currency']}: {result['quote_score']})")
        
        print(f"\nSummary: {successful}/{total} tests passed")
        
        if successful == total:
            print("\n🎉 All tests passed! Pulse Analysis is working correctly.")
            print("\nYou can now:")
            print("1. Run full analysis: python -c \"from scheduler.pulse_analyzer import run_pulse_analysis; run_pulse_analysis('1h')\"")
            print("2. Check results in Supabase pulse_scores table")
            print("3. Integrate with your scheduler for automated runs")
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
    required_vars = ['SUPABASE_URL', 'SUPABASE_KEY']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing environment variables: {', '.join(missing_vars)}")
        print("Please check your config.env file")
        sys.exit(1)
    
    # Run test
    success = test_pulse_analyzer()
    
    if success:
        print("\n✅ Test completed successfully!")
        sys.exit(0)
    else:
        print("\n❌ Test failed.")
        sys.exit(1)

if __name__ == "__main__":
    main() 