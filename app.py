from flask import Flask, jsonify, redirect
from dash_app import init_dash
from db import init_db
from scheduler import start_scheduler
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv('config.env')

def create_app():
    app = Flask(__name__)
    
    # Set Flask secret key from environment
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    try:
        init_db(app)  # Initialize Supabase PostgreSQL DB
        print("✅ Database initialized successfully")
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return None
    
    init_dash(app)  # Attach Dash app
    start_scheduler(app)  # Start scheduler

    @app.route('/')
    def index():
        return redirect('/dashboard/')

    @app.route('/api/test')
    def test():
        return jsonify({'status': 'ok', 'message': 'Flask is running!'})

    @app.route('/api/db-test')
    def db_test():
        try:
            from db.models import db
            from sqlalchemy import text
            # Test database connection
            db.session.execute(text('SELECT 1'))
            return jsonify({'status': 'ok', 'message': 'Database connection successful!'})
        except Exception as e:
            return jsonify({'status': 'error', 'message': f'Database connection failed: {str(e)}'})

    return app

if __name__ == '__main__':
    app = create_app()
    if app:
        app.run(debug=True)
        print(" * Running on http://127.0.0.1:5000/ (Press CTRL+C to quit)")
    else:
        print("❌ Failed to start application due to database connection issues")