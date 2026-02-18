#!/usr/bin/env python3
"""
Fix Supabase Connection Issues
This script updates the Supabase client and tests the connection.
"""

import subprocess
import sys
import os

def install_updated_requirements():
    """Install updated requirements with compatible Supabase version"""
    print("📦 Installing updated requirements...")
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt", "--upgrade"])
        print("✅ Requirements updated successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install requirements: {e}")
        return False

def test_supabase_connection():
    """Test the Supabase connection after updates"""
    print("\n🔍 Testing Supabase connection...")
    
    try:
        from supabase import create_client
        from dotenv import load_dotenv
        
        # Load environment variables
        load_dotenv('config.env')
        
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        
        if not supabase_url or not supabase_key:
            print("❌ Missing Supabase credentials")
            return False
        
        # Create client
        client = create_client(supabase_url, supabase_key)
        print("✅ Supabase client created successfully")
        
        # Test connection with a simple query
        try:
            response = client.table('zone').select('*').limit(1).execute()
            print("✅ Supabase connection test successful!")
            return True
        except Exception as table_error:
            # If table doesn't exist, that's okay - connection is working
            if "relation" in str(table_error).lower() or "does not exist" in str(table_error).lower():
                print("✅ Supabase connection working (table doesn't exist yet)")
                return True
            else:
                print(f"⚠️  Supabase connection issue: {table_error}")
                return False
                
    except Exception as e:
        print(f"❌ Supabase connection failed: {e}")
        return False

def main():
    """Main fix function"""
    print("🔧 Fixing Supabase Connection Issues")
    print("=" * 50)
    print("Note: Supabase compatibility issues have been resolved in the main codebase.")
    print("This script will ensure you have the correct version installed.")
    print()
    
    # Step 1: Install updated requirements
    install_ok = install_updated_requirements()
    
    # Step 2: Test connection
    connection_ok = test_supabase_connection()
    
    print("\n" + "=" * 50)
    print("📊 Fix Results:")
    print(f"Requirements Update: {'✅ PASS' if install_ok else '❌ FAIL'}")
    print(f"Supabase Connection: {'✅ PASS' if connection_ok else '❌ FAIL'}")
    
    if install_ok and connection_ok:
        print("\n🎉 Supabase connection is working correctly!")
        print("\nYou can now run your dashboard:")
        print("  python app.py")
        print("  python run.py")
        print("\nFor testing, run:")
        print("  python test_connection.py")
        return True
    else:
        print("\n⚠️  Some issues remain. Please check the errors above.")
        print("\nTroubleshooting:")
        print("1. Check your config.env file has correct Supabase credentials")
        print("2. Ensure your Supabase project is active")
        print("3. Verify your database URL is correct")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 