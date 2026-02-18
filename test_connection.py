#!/usr/bin/env python3
"""
Test script to verify Supabase connection and database setup
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

def test_environment():
    """Test if environment variables are loaded correctly"""
    print("🔍 Testing environment variables...")
    
    required_vars = ['SUPABASE_URL', 'SUPABASE_KEY', 'DATABASE_URL']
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

def test_supabase_connection():
    """Test Supabase client connection"""
    print("\n🔍 Testing Supabase connection...")
    
    try:
        from supabase import create_client
        
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        
        if not supabase_url or not supabase_key:
            print("❌ Missing Supabase credentials")
            return False
        
        client = create_client(supabase_url, supabase_key)
        print("✅ Supabase client created successfully")
        return True
        
    except Exception as e:
        print(f"❌ Supabase connection failed: {e}")
        return False

def test_database_connection():
    """Test PostgreSQL database connection"""
    print("\n🔍 Testing PostgreSQL database connection...")
    
    try:
        from flask import Flask
        from db import init_db
        
        app = Flask(__name__)
        init_db(app)
        
        with app.app_context():
            from db.models import db
            from sqlalchemy import text
            result = db.session.execute(text('SELECT 1')).fetchone()
            print("✅ Database connection successful!")
            return True
            
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Starting Forex Dashboard connection tests...\n")
    
    # Test 1: Environment variables
    env_ok = test_environment()
    
    # Test 2: Supabase connection
    supabase_ok = test_supabase_connection()
    
    # Test 3: Database connection
    db_ok = test_database_connection()
    
    print("\n" + "="*50)
    print("📊 Test Results:")
    print(f"Environment Variables: {'✅ PASS' if env_ok else '❌ FAIL'}")
    print(f"Supabase Connection: {'✅ PASS' if supabase_ok else '❌ FAIL'}")
    print(f"Database Connection: {'✅ PASS' if db_ok else '❌ FAIL'}")
    
    if all([env_ok, supabase_ok, db_ok]):
        print("\n🎉 All tests passed! Your Forex Dashboard is ready to connect to Supabase.")
        return True
    else:
        print("\n⚠️  Some tests failed. Please check your configuration.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 