# Forex Dashboard - Changelog

## [2024-01-XX] - Supabase Compatibility Fix

### Fixed
- **Supabase Client Error**: Resolved "Client.__init__() got an unexpected keyword argument 'proxy'" error
- **Version Compatibility**: Downgraded supabase package to version 1.2.0 for better compatibility
- **Import Issues**: Fixed module import errors in fetch_prices.py
- **Connection Stability**: Improved Supabase connection reliability

### Changed
- Updated requirements.txt to use supabase==1.2.0
- Modified fetch_prices.py to use compatible client initialization
- Updated documentation to reflect the fixes

### Added
- Enhanced error handling in supabase_client.py
- Improved connection testing with test_connection.py
- Better logging for Supabase client initialization

## [Previous] - Initial Setup

### Added
- Complete Forex Dashboard with Flask and Dash
- Supabase PostgreSQL integration
- Twelve Data API integration for price data
- Email alert system
- Background scheduler for automated tasks
- Multiple dashboard pages (COT, CSI, Pulse, etc.)
- Supply/Demand zone analysis
- Position sizing calculations

### Features
- Real-time price data fetching and storage
- Automated alert system for zone entries
- Comprehensive forex analysis tools
- Modern web interface with Plotly charts
- Background task scheduling
- Email notifications for trading alerts

---

## Installation Notes

### Dependencies
- Flask==3.1.1
- dash==3.1.1
- pandas==2.3.1
- plotly==6.2.0
- flask-sqlalchemy==3.1.1
- APScheduler==3.11.0
- python-dotenv==1.0.0
- requests==2.31.0
- **supabase==1.2.0** (Fixed version)
- psycopg2-binary==2.9.9

### Environment Variables
Required in `config.env`:
- TWELVE_DATA_API_KEY
- SUPABASE_URL
- SUPABASE_KEY
- DATABASE_URL
- SMTP_SERVER, SMTP_PORT, SMTP_USER, SMTP_PASS (for alerts)
- SECRET_KEY (for Flask)

### Running the App
```bash
cd forex_dashboard
python app.py
# or
python run.py
```

Access at: http://127.0.0.1:5000/ 