#!/usr/bin/env python3
"""
Setup script for Forex Dashboard with Supabase integration
"""

import subprocess
import sys
import os

def install_requirements():
    """Install required Python packages"""
    print("📦 Installing required packages...")
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Requirements installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install requirements: {e}")
        return False

def check_config():
    """Check if config.env exists"""
    print("🔍 Checking configuration...")
    
    if os.path.exists('config.env'):
        print("✅ config.env file found")
        return True
    else:
        print("❌ config.env file not found")
        print("Please create config.env with your Supabase credentials")
        return False

def main():
    """Run setup process"""
    print("🚀 Setting up Forex Dashboard with Supabase...\n")
    
    # Step 1: Install requirements
    req_ok = install_requirements()
    
    # Step 2: Check configuration
    config_ok = check_config()
    
    print("\n" + "="*50)
    print("📊 Setup Results:")
    print(f"Requirements Installation: {'✅ PASS' if req_ok else '❌ FAIL'}")
    print(f"Configuration Check: {'✅ PASS' if config_ok else '❌ FAIL'}")
    
    if req_ok and config_ok:
        print("\n🎉 Setup completed successfully!")
        print("\nNext steps:")
        print("1. Run: python test_connection.py")
        print("2. Run: python app.py")
        return True
    else:
        print("\n⚠️  Setup failed. Please check the errors above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 