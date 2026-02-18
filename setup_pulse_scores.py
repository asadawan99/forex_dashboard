#!/usr/bin/env python3
"""
Setup Pulse Scores Table

This script helps you create the pulse_scores table manually in Supabase.
Since the exec_sql function may not be available, this provides instructions
for manual table creation.

Usage:
    python setup_pulse_scores.py
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

def main():
    """Main function"""
    print("🔧 Pulse Scores Table Setup")
    print("=" * 50)
    
    # Check environment
    required_vars = ['SUPABASE_URL', 'SUPABASE_KEY']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing environment variables: {', '.join(missing_vars)}")
        print("Please check your config.env file")
        return
    
    print("✅ Environment variables found")
    
    try:
        from supabase import create_client, Client
        
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        
        supabase: Client = create_client(supabase_url, supabase_key)
        print("✅ Supabase client initialized")
        
        # Check if table exists
        try:
            result = supabase.table('pulse_scores').select('id').limit(1).execute()
            print("✅ pulse_scores table already exists!")
            print("You can now run the Pulse Analysis module.")
            return
        except Exception:
            print("❌ pulse_scores table does not exist")
        
        print("\n📋 Manual Setup Instructions:")
        print("=" * 50)
        print("1. Go to your Supabase dashboard")
        print("2. Navigate to SQL Editor")
        print("3. Copy and paste the following SQL:")
        print("\n" + "-" * 50)
        
        # Read and display the SQL script
        try:
            with open('create_pulse_scores_table.sql', 'r') as f:
                sql_content = f.read()
                print(sql_content)
        except FileNotFoundError:
            print("-- Create pulse_scores table")
            print("CREATE TABLE IF NOT EXISTS pulse_scores (")
            print("    id SERIAL PRIMARY KEY,")
            print("    pair VARCHAR(20) NOT NULL,")
            print("    timeframe VARCHAR(10) NOT NULL,")
            print("    timestamp TIMESTAMP WITH TIME ZONE NOT NULL,")
            print("    score DECIMAL(5, 2) NOT NULL,")
            print("    direction VARCHAR(10) NOT NULL,")
            print("    base_currency VARCHAR(3) NOT NULL,")
            print("    base_score INTEGER NOT NULL,")
            print("    quote_currency VARCHAR(3) NOT NULL,")
            print("    quote_score INTEGER NOT NULL,")
            print("    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()")
            print(");")
        
        print("-" * 50)
        print("\n4. Click 'Run' to execute the SQL")
        print("5. Come back and run: python test_pulse_analyzer.py")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main() 