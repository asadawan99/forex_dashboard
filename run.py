#!/usr/bin/env python3
"""
Forex Dashboard Runner
This script helps you start the Forex Dashboard with proper setup.
"""

import os
import sys
import subprocess
from pathlib import Path

def check_virtual_environment():
    """Check if virtual environment is activated"""
    return hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix)

def check_dependencies():
    """Check if required packages are installed"""
    try:
        import flask
        import dash
        import pandas
        import plotly
        import supabase
        import psycopg2
        print("✅ All required packages are installed")
        return True
    except ImportError as e:
        print(f"❌ Missing package: {e}")
        return False

def check_config():
    """Check if config.env exists and is readable"""
    config_path = Path('config.env')
    if not config_path.exists():
        print("❌ config.env file not found!")
        print("Please create config.env with your Supabase credentials")
        return False
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            content = f.read()
        print("✅ config.env file found and readable")
        return True
    except UnicodeDecodeError:
        print("❌ config.env file has encoding issues!")
        print("Please re-save config.env as UTF-8 (no BOM)")
        return False

def main():
    """Main runner function"""
    print("🚀 Forex Dashboard Startup")
    print("=" * 50)
    
    # Check virtual environment
    if not check_virtual_environment():
        print("⚠️  Virtual environment not detected")
        print("Please activate your virtual environment:")
        print("  .\\.venv\\Scripts\\activate  # Windows")
        print("  source .venv/bin/activate   # Linux/Mac")
        return False
    
    print("✅ Virtual environment is active")
    
    # Check dependencies
    if not check_dependencies():
        print("Please install dependencies:")
        print("  pip install -r requirements.txt")
        return False
    
    # Check configuration
    if not check_config():
        return False
    
    print("\n🎉 All checks passed! Starting the dashboard...")
    print("=" * 50)
    
    # Import and run the app
    try:
        from app import create_app
        app = create_app()
        if app:
            print("✅ Dashboard started successfully!")
            print("🌐 Open your browser to: http://127.0.0.1:5000/")
            print("📊 Dashboard URL: http://127.0.0.1:5000/dashboard/")
            print("\nPress Ctrl+C to stop the server")
            app.run(debug=True, host='127.0.0.1', port=5000)
        else:
            print("❌ Failed to start dashboard")
            return False
    except Exception as e:
        print(f"❌ Error starting dashboard: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 