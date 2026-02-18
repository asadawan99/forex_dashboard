#!/usr/bin/env python3
"""
Create price_data table in Supabase

This script creates the price_data table for storing raw OHLCV candle data.
Run this before using the updated fetch_prices.py to ensure the table exists.

Usage:
    python create_price_data_table.py
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

def create_price_data_table():
    """Create the price_data table in Supabase"""
    print("🔧 Creating price_data table in Supabase...")
    print("=" * 50)
    
    try:
        # Import Supabase client
        from supabase import create_client, Client
        
        # Get Supabase credentials
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        
        if not supabase_url or not supabase_key:
            print("❌ Missing Supabase credentials in config.env")
            print("Please check your SUPABASE_URL and SUPABASE_KEY variables")
            return False
        
        # Initialize Supabase client
        supabase: Client = create_client(supabase_url, supabase_key)
        print("✅ Supabase client initialized")
        
        # SQL to create the price_data table
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS price_data (
            id SERIAL PRIMARY KEY,
            pair VARCHAR(20) NOT NULL,
            interval VARCHAR(10) NOT NULL,
            datetime TIMESTAMP WITH TIME ZONE NOT NULL,
            open DECIMAL(10, 5) NOT NULL,
            high DECIMAL(10, 5) NOT NULL,
            low DECIMAL(10, 5) NOT NULL,
            close DECIMAL(10, 5) NOT NULL,
            volume DECIMAL(15, 2) DEFAULT 0,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        );
        """
        
        # Create unique index for deduplication
        create_unique_index_sql = """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_price_data_unique 
        ON price_data (pair, interval, datetime);
        """
        
        # Create performance indexes
        create_indexes_sql = """
        CREATE INDEX IF NOT EXISTS idx_price_data_pair_interval 
        ON price_data (pair, interval);
        
        CREATE INDEX IF NOT EXISTS idx_price_data_datetime 
        ON price_data (datetime);
        
        CREATE INDEX IF NOT EXISTS idx_price_data_interval 
        ON price_data (interval);
        """
        
        # Execute the SQL statements
        print("Creating price_data table...")
        result = supabase.rpc('exec_sql', {'sql': create_table_sql}).execute()
        print("✅ price_data table created")
        
        print("Creating unique index for deduplication...")
        result = supabase.rpc('exec_sql', {'sql': create_unique_index_sql}).execute()
        print("✅ Unique index created")
        
        print("Creating performance indexes...")
        result = supabase.rpc('exec_sql', {'sql': create_indexes_sql}).execute()
        print("✅ Performance indexes created")
        
        print("\n🎉 price_data table setup completed successfully!")
        print("\nTable schema:")
        print("- id (serial PK)")
        print("- pair (string)")
        print("- interval (string) - 1h, 4h, 1day")
        print("- datetime (timestamp)")
        print("- open (float)")
        print("- high (float)")
        print("- low (float)")
        print("- close (float)")
        print("- volume (float)")
        print("- created_at (timestamp)")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error creating price_data table: {e}")
        print("\nManual Setup Instructions:")
        print("1. Go to your Supabase dashboard")
        print("2. Navigate to SQL Editor")
        print("3. Run the SQL from create_price_data_table.sql")
        print("4. Or create the table manually with the schema above")
        return False

def check_table_exists():
    """Check if price_data table exists"""
    try:
        from supabase import create_client, Client
        
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        
        if not supabase_url or not supabase_key:
            return False
        
        supabase: Client = create_client(supabase_url, supabase_key)
        
        # Try to query the table
        result = supabase.table('price_data').select('id').limit(1).execute()
        return True
        
    except Exception:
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
    
    # Check if table already exists
    if check_table_exists():
        print("✅ price_data table already exists")
        print("You can proceed with using the updated fetch_prices.py")
        sys.exit(0)
    
    # Create the table
    success = create_price_data_table()
    
    if success:
        print("\n✅ price_data table created successfully!")
        print("You can now use the updated fetch_prices.py to store data in this table")
        sys.exit(0)
    else:
        print("\n❌ Failed to create price_data table")
        sys.exit(1)

if __name__ == "__main__":
    main() 