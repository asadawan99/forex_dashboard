#!/usr/bin/env python3
"""
Create Pulse Scores Table in Supabase

This script creates the pulse_scores table in your Supabase database
with the correct structure for Pulse Analysis data.

Usage:
    python create_pulse_table.py
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

def create_pulse_scores_table():
    """Create the pulse_scores table in Supabase"""
    print("🔧 Creating pulse_scores table in Supabase...")
    
    try:
        from supabase import create_client
        
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        
        if not supabase_url or not supabase_key:
            print("❌ Missing Supabase credentials")
            return False
        
        # Create Supabase client
        client = create_client(supabase_url, supabase_key)
        print("✅ Supabase client created successfully")
        
        # SQL to create the table
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS pulse_scores (
            id SERIAL PRIMARY KEY,
            pair VARCHAR(20) NOT NULL,
            interval VARCHAR(10) NOT NULL,
            datetime TIMESTAMP WITH TIME ZONE NOT NULL,
            open DECIMAL(15, 5) NOT NULL,
            high DECIMAL(15, 5) NOT NULL,
            low DECIMAL(15, 5) NOT NULL,
            close DECIMAL(15, 5) NOT NULL,
            volume DECIMAL(20, 5) NOT NULL DEFAULT 0,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        );
        """
        
        # Create unique constraint
        unique_index_sql = """
        CREATE UNIQUE INDEX IF NOT EXISTS pulse_scores_unique_idx 
        ON pulse_scores (pair, interval, datetime);
        """
        
        # Create performance indexes
        performance_indexes_sql = """
        CREATE INDEX IF NOT EXISTS pulse_scores_pair_interval_idx 
        ON pulse_scores (pair, interval);

        CREATE INDEX IF NOT EXISTS pulse_scores_datetime_idx 
        ON pulse_scores (datetime DESC);
        """
        
        # Execute the SQL statements
        print("📝 Creating table structure...")
        client.rpc('exec_sql', {'sql': create_table_sql}).execute()
        print("✅ Table created successfully")
        
        print("📝 Creating unique constraint...")
        client.rpc('exec_sql', {'sql': unique_index_sql}).execute()
        print("✅ Unique constraint created")
        
        print("📝 Creating performance indexes...")
        client.rpc('exec_sql', {'sql': performance_indexes_sql}).execute()
        print("✅ Performance indexes created")
        
        # Verify the table exists by trying to insert a test row
        try:
            test_data = {
                'pair': 'TEST/USD',
                'interval': '1h',
                'datetime': '2024-01-01T00:00:00Z',
                'open': 1.0000,
                'high': 1.0001,
                'low': 0.9999,
                'close': 1.0000,
                'volume': 0
            }
            
            # Try to insert test data
            insert_result = client.table('pulse_scores').upsert(
                test_data,
                on_conflict='pair,interval,datetime'
            ).execute()
            
            print("✅ Table structure verified - test insert successful")
            
            # Clean up test data
            client.table('pulse_scores').delete().eq('pair', 'TEST/USD').execute()
            print("✅ Test data cleaned up")
            
            return True
            
        except Exception as e:
            print(f"⚠️  Table created but verification failed: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Error creating pulse_scores table: {e}")
        return False

def check_table_exists():
    """Check if the pulse_scores table exists"""
    try:
        from supabase import create_client
        
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        
        if not supabase_url or not supabase_key:
            return False
        
        client = create_client(supabase_url, supabase_key)
        
        # Try to query the table
        result = client.table('pulse_scores').select('id').limit(1).execute()
        return True
        
    except Exception as e:
        if "does not exist" in str(e):
            return False
        else:
            print(f"⚠️  Error checking table: {e}")
            return False

def main():
    """Main function"""
    print("🔧 Pulse Scores Table Creation")
    print("=" * 50)
    print("This script will create the pulse_scores table in your Supabase database")
    print("for storing Pulse Analysis OHLCV data.")
    print()
    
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
    
    # Check if table already exists
    if check_table_exists():
        print("✅ pulse_scores table already exists")
        print("You can now run the Pulse Analysis automation")
        print("\nNext steps:")
        print("1. Test the Pulse Analysis: python test_pulse_fetch.py")
        print("2. Run initial load: python run_pulse_initial.py")
        print("3. Start dashboard: python app.py")
        sys.exit(0)
    
    # Create the table
    if create_pulse_scores_table():
        print("\n🎉 pulse_scores table created successfully!")
        print("You can now run the Pulse Analysis automation")
        print("\nNext steps:")
        print("1. Test the Pulse Analysis: python test_pulse_fetch.py")
        print("2. Run initial load: python run_pulse_initial.py")
        print("3. Start dashboard: python app.py")
    else:
        print("\n❌ Failed to create pulse_scores table")
        print("Please check your Supabase credentials and try again")
        sys.exit(1)

if __name__ == "__main__":
    main() 