# Forex Dashboard - Quick Start Guide

## 🚀 Quick Setup (5 minutes)

### Step 1: Create Virtual Environment
```bash
python -m venv .venv
```

### Step 2: Activate Virtual Environment
**Windows:**
```bash
.\.venv\Scripts\activate
```

**Linux/Mac:**
```bash
source .venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Test Connection (Recommended)
Test your setup before running:
```bash
python test_connection.py
```

**Note:** Supabase connection issues have been fixed by using a compatible version (1.2.0). If you still see errors, run:
```bash
python fix_supabase.py
```

### Step 5: Run the Dashboard
```bash
python run.py
```

**OR**
```bash
python app.py
```

### Step 6: Open Your Browser
- **Main URL:** http://127.0.0.1:5000/
- **Dashboard:** http://127.0.0.1:5000/dashboard/

---

## 🔧 Configuration

Your `config.env` file should contain:

```env
# Twelve Data API Configuration
TWELVE_DATA_API_KEY=bbd391a95b6946799ae05835ef1a3b17

# Supabase Configuration
SUPABASE_URL=https://suymhkkarqunuhebdgll.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InN1eW1oa2thcnF1bnVoZWJkZ2xsIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTIyNjA0MjcsImV4cCI6MjA2NzgzNjQyN30.1DTGuX4P3Dliz7PHNTWow3zeRoliV44sKbeecMovsWg
DATABASE_URL=postgresql://postgres:123456789@db.suymhkkarqunuhebdgll.supabase.co:5432/postgres

# Email Configuration (for alerts)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_app_password_here

# Flask Configuration
FLASK_ENV=development
SECRET_KEY=your_secret_key_here
```

---

## 🧪 Testing

### Test Connection
```bash
python test_connection.py
```

### Test Price Fetching
```bash
python test_fetcher_small.py
```

---

## 📊 Dashboard Features

- **Homepage:** Overview with COT sentiment and recent alerts
- **Zone Summary:** Supply/demand zones with position sizing
- **COT Analysis:** Commitment of Traders data analysis
- **CSI Analysis:** Currency Strength Index monitoring
- **Pulse Analysis:** Trend strength analysis
- **Investogenie Pulse:** Advanced pulse analysis
- **Endogenous Factors:** Economic factors per currency
- **Exogenous Factors:** Global factors affecting markets

---

## 🔍 Troubleshooting

### Common Issues

1. **"No module named 'dash_app'"**
   - Make sure you're in the `forex_dashboard` directory
   - Run `python app.py` (not `python -m forex_dashboard.app`)

2. **"UnicodeDecodeError"**
   - Delete any `.env` files (only use `config.env`)
   - Re-save `config.env` as UTF-8 (no BOM)

3. **"Virtual environment not found"**
   - Create: `python -m venv .venv`
   - Activate: `.\.venv\Scripts\activate`

4. **"Missing packages"**
   - Install: `pip install -r requirements.txt`

5. **"Database connection failed"**
   - Check your Supabase credentials in `config.env`
   - Ensure your Supabase database is accessible

6. **"Supabase connection failed"**
   - **FIXED**: Supabase version compatibility issues have been resolved
   - Run: `python test_connection.py` to verify setup
   - Check your Supabase URL and key in `config.env`
   - Ensure your Supabase project is active

---

## 📁 Project Structure

```
forex_dashboard/
├── app.py                 # Main Flask application
├── run.py                 # Smart startup script
├── config.env             # Environment variables
├── requirements.txt       # Python dependencies
├── README.md             # Detailed documentation
├── QUICK_START.md        # This file
│
├── db/                   # Database models and setup
├── dash_app/             # Dashboard pages
├── scheduler/            # Background tasks
└── alerts/              # Email and notification system
```

---

## 🎯 Next Steps

1. **Customize Alerts:** Update email settings in `config.env`
2. **Add Real Data:** Replace dummy data with real API calls
3. **Deploy:** Consider deploying to Heroku or similar platform
4. **Monitor:** Set up logging and monitoring for production use

---

## 📞 Support

If you encounter issues:

1. Check the console output for error messages
2. Run `python test_connection.py` to diagnose issues
3. Verify your Supabase credentials
4. Ensure all dependencies are installed

**Happy Trading! 📈** 