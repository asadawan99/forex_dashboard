#!/usr/bin/env python3
"""
Check price_data table and cleanup pulse_scores table

This script:
1. Checks if price_data table exists and has data
2. Shows data statistics for price_data table
3. Deletes the pulse_scores table (since we're using price_data now)

Usage:
    python check_and_cleanup_tables.py
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

def check_price_data_table():
    """Check if price_data table exists and has data"""
    print("🔍 Checking price_data table...")
    print("=" * 50)
    
    try:
        from supabase import create_client, Client
        
        # Get Supabase credentials
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        
        if not supabase_url or not supabase_key:
            print("❌ Missing Supabase credentials in config.env")
            return False
        
        # Initialize Supabase client
        supabase: Client = create_client(supabase_url, supabase_key)
        
        # Check if price_data table exists
        try:
            result = supabase.table('price_data').select('count', count='exact').execute()
            total_records = result.count
            print(f"✅ price_data table exists with {total_records} records")
            
            if total_records > 0:
                # Get sample data to show structure
                sample_data = supabase.table('price_data').select('*').limit(5).execute()
                print(f"\n📊 Sample data from price_data table:")
                for i, record in enumerate(sample_data.data, 1):
                    print(f"Record {i}: {record['pair']} {record['interval']} {record['datetime']}")
                
                # Get data by interval
                intervals = ['1h', '4h', '1day']
                for interval in intervals:
                    interval_count = supabase.table('price_data').select('count', count='exact').eq('interval', interval).execute()
                    print(f"  {interval}: {interval_count.count} records")
                
                # Get unique pairs
                pairs_result = supabase.table('price_data').select('pair').execute()
                unique_pairs = list(set([record['pair'] for record in pairs_result.data]))
                print(f"\n📈 Unique pairs: {len(unique_pairs)}")
                print(f"Pairs: {', '.join(unique_pairs[:10])}{'...' if len(unique_pairs) > 10 else ''}")
                
                return True
            else:
                print("⚠️  price_data table exists but has no data")
                return False
                
        except Exception as e:
            print(f"❌ Error checking price_data table: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Error connecting to Supabase: {e}")
        return False

def check_pulse_scores_table():
    """Check if pulse_scores table exists and has data"""
    print("\n🔍 Checking pulse_scores table...")
    print("=" * 50)
    
    try:
        from supabase import create_client, Client
        
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        
        supabase: Client = create_client(supabase_url, supabase_key)
        
        try:
            result = supabase.table('pulse_scores').select('count', count='exact').execute()
            total_records = result.count
            print(f"📊 pulse_scores table exists with {total_records} records")
            
            if total_records > 0:
                # Show sample data
                sample_data = supabase.table('pulse_scores').select('*').limit(3).execute()
                print(f"\n📋 Sample data from pulse_scores table:")
                for i, record in enumerate(sample_data.data, 1):
                    print(f"Record {i}: {record}")
                
                return True
            else:
                print("ℹ️  pulse_scores table exists but is empty")
                return True
                
        except Exception as e:
            print(f"❌ Error checking pulse_scores table: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Error connecting to Supabase: {e}")
        return False

def delete_pulse_scores_table():
    """Delete the pulse_scores table"""
    print("\n🗑️  Deleting pulse_scores table...")
    print("=" * 50)
    
    try:
        from supabase import create_client, Client
        
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        
        supabase: Client = create_client(supabase_url, supabase_key)
        
        # Drop the table
        drop_table_sql = "DROP TABLE IF EXISTS pulse_scores CASCADE;"
        
        try:
            result = supabase.rpc('exec_sql', {'sql': drop_table_sql}).execute()
            print("✅ pulse_scores table deleted successfully")
            return True
            
        except Exception as e:
            print(f"❌ Error deleting pulse_scores table: {e}")
            print("You may need to delete it manually from the Supabase dashboard")
            return False
            
    except Exception as e:
        print(f"❌ Error connecting to Supabase: {e}")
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
    
    print("🔧 Table Check and Cleanup Script")
    print("=" * 60)
    
    # Check price_data table
    price_data_exists = check_price_data_table()
    
    # Check pulse_scores table
    pulse_scores_exists = check_pulse_scores_table()
    
    if not price_data_exists:
        print("\n❌ price_data table doesn't exist or has no data")
        print("Please run: python create_price_data_table.py")
        print("Then fetch some data before deleting pulse_scores")
        sys.exit(1)
    
    if not pulse_scores_exists:
        print("\nℹ️  pulse_scores table doesn't exist - nothing to delete")
        sys.exit(0)
    
    # Ask for confirmation before deleting
    print("\n⚠️  WARNING: About to delete pulse_scores table")
    print("This action cannot be undone!")
    print("Make sure you have backed up any important data.")
    
    response = input("\nDo you want to proceed with deleting pulse_scores table? (yes/no): ")
    
    if response.lower() in ['yes', 'y']:
        success = delete_pulse_scores_table()
        if success:
            print("\n✅ Cleanup completed successfully!")
            print("✅ price_data table is ready for use")
            print("✅ pulse_scores table has been deleted")
        else:
            print("\n❌ Failed to delete pulse_scores table")
            print("Please delete it manually from Supabase dashboard")
    else:
        print("\n❌ Operation cancelled by user")
        print("pulse_scores table was not deleted")

if __name__ == "__main__":
    main() 