#!/usr/bin/env python3
"""
Initial Pulse Analysis Data Load Script

This script performs the initial load of Pulse Analysis data from Twelve Data API.
It should be run once to populate the pulse_scores table with historical data.

Usage:
    python run_pulse_initial.py
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

def check_environment():
    """Check if required environment variables are set"""
    print("🔍 Checking environment variables...")
    
    required_vars = ['TWELVE_DATA_API_KEY', 'SUPABASE_URL', 'SUPABASE_KEY']
    missing_vars = []
    
    for var in required_vars:
        value = os.getenv(var)
        if value:
            print(f"✅ {var}: {'*' * 10}...{value[-10:] if len(value) > 10 else value}")
        else:
            print(f"❌ {var}: Not found")
            missing_vars.append(var)
    
    if missing_vars:
        print(f"\n❌ Missing environment variables: {', '.join(missing_vars)}")
        return False
    
    print("✅ All environment variables are set")
    return True

def run_initial_pulse_load():
    """Run the initial Pulse Analysis data load"""
    print("\n🚀 Starting initial Pulse Analysis data load...")
    print("This will fetch ~500 candles for each of the 28 pairs across 3 intervals (1h, 4h, 1day)")
    print("Total API calls: 84 (28 pairs × 3 intervals)")
    print("Estimated time: ~11 minutes (8 seconds delay between calls)")
    print()
    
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
        
        from scheduler.fetch_prices import fetch_and_store_pulse_data_initial
        
        # Run the initial load
        results = fetch_and_store_pulse_data_initial()
        
        # Display results
        print("\n" + "="*60)
        print("📊 Initial Pulse Data Load Results:")
        print("="*60)
        
        successful = 0
        failed = 0
        
        for pair_interval, success in results.items():
            status = "✅" if success else "❌"
            print(f"{status} {pair_interval}")
            if success:
                successful += 1
            else:
                failed += 1
        
        print("\n" + "="*60)
        print(f"Summary: {successful} successful, {failed} failed")
        print(f"Success Rate: {(successful/(successful+failed)*100):.1f}%")
        
        if successful > 0:
            print("\n🎉 Initial Pulse data load completed successfully!")
            print("The pulse_scores table now contains historical data for Pulse Analysis.")
            print("\nNext steps:")
            print("1. The scheduler will automatically update data every 6 hours")
            print("2. You can access Pulse Analysis in your dashboard")
            print("3. Data will grow over time with no overwrites")
            return True
        else:
            print("\n❌ No data was successfully loaded. Please check the errors above.")
            return False
            
    except Exception as e:
        print(f"\n❌ Error during initial Pulse data load: {e}")
        return False

def main():
    """Main function"""
    print("🔧 Initial Pulse Analysis Data Load")
    print("=" * 50)
    print("This script will populate the pulse_scores table with historical data")
    print("for all 28 forex pairs across 1h, 4h, and 1day intervals.")
    print()
    
    # Check environment
    env_ok = check_environment()
    if not env_ok:
        print("\n❌ Environment check failed. Please fix the issues above.")
        sys.exit(1)
    
    # Confirm with user
    print("\n⚠️  This will make 84 API calls to Twelve Data (estimated 11 minutes)")
    response = input("Do you want to continue? (y/N): ").strip().lower()
    
    if response not in ['y', 'yes']:
        print("❌ Initial load cancelled.")
        sys.exit(0)
    
    # Run the initial load
    success = run_initial_pulse_load()
    
    if success:
        print("\n✅ Initial Pulse data load completed successfully!")
        sys.exit(0)
    else:
        print("\n❌ Initial Pulse data load failed.")
        sys.exit(1)

if __name__ == "__main__":
    main() 