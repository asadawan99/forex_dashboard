import os
from supabase import create_client, Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

def get_supabase_client():
    """Initialize and return Supabase client"""
    supabase_url = os.getenv('SUPABASE_URL')
    supabase_key = os.getenv('SUPABASE_KEY')
    
    if not supabase_url or not supabase_key:
        raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in environment variables")
    
    try:
        # Create client with proper error handling
        client = create_client(supabase_url, supabase_key)
        return client
    except Exception as e:
        print(f"Error creating Supabase client: {e}")
        raise

def test_supabase_connection():
    """Test the Supabase connection"""
    try:
        client = get_supabase_client()
        print("✅ Supabase client created successfully!")
        
        # Test a simple query to verify connection
        try:
            # Try to access a table (this will fail if connection is bad)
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

if __name__ == "__main__":
    test_supabase_connection() 