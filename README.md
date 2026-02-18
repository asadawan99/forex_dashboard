# 🆕 COT Module Overhaul (2026-02)

## Major Upgrades
The Commitment of Traders (COT) module has been completely refactored for accuracy, performance, and maintainability.

### 1. Robust Data Engine
- **Dedicated Tables**: Replaced the monolithic `cot_data` table with individual, optimized tables for each asset (e.g., `cot_eur`, `cot_gold`, `cot_btc`).
- **Precision Parsing**: Switched to a **CFTC Code-based parsing system** (prioritizing codes like `088691` for Gold over text matches), ensuring 100% data accuracy.
- **Data Hygiene**:
    - **Gold**: Explicitly excludes "Micro" and "Coinbase" contracts to prevent data corruption.
    - **Bitcoin**: Explicitly excludes "Micro" and "Nano" contracts, ensuring only Standard contract data (Open Interest ~24k vs 118k) is stored.

### 2. Dashboard Enhancements
- **Weekly Summary View**: efficiently aggregates the latest report for all 14 assets.
- **Historical Detail View**: Deep dive into the full history of any specific asset.
- **Advanced Metrics**: Now calculates Net Positions, % Open Interest, 3-Year COT Index, and RSI (Wilco) on the fly.
- **Interactive UI**: Added filtering (Commercial/Non-Commercial), sorting, and color-coded changes.

### 3. Management Utilities
We introduced a powerful utility to manage data granually:
- **Refresh Specific Asset**: You can now clear and re-fetch history for a single asset without affecting others.
- **Command**: `python refresh_asset.py [SYMBOL] --history`
- **Example**: `python refresh_asset.py GOLD --history` (Fixes Gold data by reloading from 2022).
- **Workflow**: See `.agent/workflows/refresh_asset.md` for a step-by-step guide.

---

# 🆕 CSI Page Major Update (2024-06)

## What’s New

- **CSI Analysis Page Overhaul:**  
  The Currency Strength Index (CSI) dashboard page (`dash_app/csi_page.py`) has been completely rewritten for speed, smoothness, and professional quality.
    - **Now uses precomputed, smoothed, normalized CSI data** from the `csi_data` table in Supabase.
    - **No more live computation or per-timestamp normalization** (no jagged jumps).
    - **Supports timeframe selection** (`1h`, `4h`, `1day`) and **smoothing window selection** (default 10, options 5/10/20/30).
    - **Professional, interactive Plotly chart**:  
      - X-axis: datetime  
      - Y-axis: normalized CSI (0–100)  
      - One colored line per currency (USD, EUR, JPY, GBP, AUD, CAD, CHF, NZD)  
      - Consistent color legend, hover tooltips, zoom, pan, and scroll.
    - **Responsive, trader-friendly layout** using Dash Bootstrap Components (if available).
    - **Load Data button** triggers fetching and plotting of the selected data.
    - **Full integration** with the main dashboard navigation and callback system.

## Database Schema

- **CSI Data Table (`csi_data`)**  
  Stores precomputed, smoothed, normalized CSI scores for all currencies and timeframes.
  ```sql
  create table public.csi_data (
    id serial primary key,
    currency varchar(10) not null,
    timestamp timestamp not null,
    timeframe varchar(10) not null,
    strength double precision,
    is_extreme boolean,
    smoothing_window integer
  );
  ```
  - Data is expected to be precomputed and loaded into this table (not calculated live in the dashboard).

## Usage

- **To use the new CSI page:**
  1. Ensure your `csi_data` table is populated with up-to-date, smoothed, normalized CSI values for all currencies, timeframes, and smoothing windows you want to support.
  2. Start the dashboard as usual (`python app.py` or `python run.py`).
  3. Navigate to **CSI Analysis** in the dashboard menu.
  4. Select your desired timeframe and smoothing window, then click **Load Data** to view the interactive chart.

## Developer Notes

- The CSI page is registered in `dash_app/__init__.py` and available at `/dashboard/csi`.
- All data fetching is done via the Supabase Python client, using credentials from `config.env`.
- The code is modular, production-quality, and includes logging for debugging.
- The chart is designed to match the look and feel of professional trading platforms (MT5/TradingView).

## Troubleshooting

- If you see “No data available”, check that your `csi_data` table is populated for the selected timeframe and smoothing window.
- Ensure your Supabase credentials are correct in `config.env`.
- All dependencies are listed in `requirements.txt` (including `dash`, `pandas`, `plotly`, `supabase-py`, `python-dotenv`, and optionally `dash-bootstrap-components`).

---

# Forex Trading Dashboard

A comprehensive Python-based web dashboard for analyzing forex markets using supply/demand zones, COT, CSI, Pulse, and other indicators.

## Features

- **Homepage**: COT sentiment summary, recent alerts, best trade setups, divergence charts
- **Zone Summary**: Supply/demand zones with position sizing calculations
- **COT Analysis**: Commitment of Traders data with bias classifications
- **CSI Analysis**: Currency Strength Index with extreme value detection
- **Pulse Analysis**: Trend strength analysis for currency pairs
- **Investogenie Pulse**: Advanced pulse analysis with detailed results
- **Endogenous Factors**: Economic factors for each currency
- **Exogenous Factors**: Global factors affecting all currencies
- **Alert System**: Email and Telegram alerts for zone entries
- **Scheduler**: Automated price monitoring and data updates
- **Price Data Automation**: Automated fetching from Twelve Data API and storage in Supabase

## 🚀 Quick Start

**For a 5-minute setup guide, see [QUICK_START.md](QUICK_START.md)**

### 1. Create Virtual Environment
```bash
python -m venv .venv
.\.venv\Scripts\activate  # Windows
# or
source .venv/bin/activate  # Linux/Mac
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Create a `config.env` file in the `forex_dashboard` directory (not `.env`!):

```
# Twelve Data API Configuration
TWELVE_DATA_API_KEY=your_twelve_data_api_key

# Supabase Configuration (for price data storage)
SUPABASE_URL=your_supabase_project_url_here
SUPABASE_KEY=your_supabase_anon_key_here
DATABASE_URL=your_postgres_connection_string

# Email Configuration (for alerts)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_app_password_here

# Flask Configuration
FLASK_ENV=development
SECRET_KEY=your_secret_key_here
```

**Do NOT use `.env` files. Only use `config.env`.**

### 4. Run the Application
From inside the `forex_dashboard` directory:
```bash
python app.py
```

**OR use the smart runner:**
```bash
python run.py
```

### 5. Access the Dashboard
Open your browser and go to: http://127.0.0.1:5000/

## Project Structure

```
forex_dashboard/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── README.md              # This file
│
├── db/
│   ├── __init__.py       # Database initialization
│   └── models.py         # SQLAlchemy models
│
├── dash_app/
│   ├── __init__.py       # Dash app setup
│   ├── homepage.py       # Homepage layout
│   ├── zone_summary.py   # Zone analysis page
│   ├── cot_page.py       # COT analysis page
│   ├── csi_page.py       # CSI analysis page
│   ├── pulse_page.py     # Pulse analysis page
│   ├── endogenous_page.py # Endogenous factors page
│   └── exogenous_page.py # Exogenous factors page
│
├── scheduler/
│   ├── __init__.py       # Scheduler setup
│   ├── tasks.py          # Background tasks
│   └── fetch_prices.py   # Price data fetching from Twelve Data API
│
└── alerts/
    ├── __init__.py       # Alert system setup
    └── email.py          # Email alert functions
```

## Troubleshooting

### ModuleNotFoundError: No module named 'dash_app'
- Make sure you are running `python app.py` from inside the `forex_dashboard` directory.
- Do NOT use `python -m forex_dashboard.app` unless you are in the parent directory and your PYTHONPATH is set up for packages.

### UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte
- This means you have a `.env` file somewhere that is not valid UTF-8.
- **Delete all `.env` files** in your project root and subfolders. Only use `config.env`.
- Make sure your `config.env` is saved as UTF-8 (no BOM).

### Supabase Client Error: Client.__init__() got an unexpected keyword argument 'proxy'
- **FIXED**: This issue has been resolved by downgrading to supabase==1.2.0 which is compatible with our codebase.
- The app now uses a stable version that doesn't have the proxy parameter issue.

### General Tips
- Always activate your virtual environment before running the app.
- If you change `config.env`, restart your app.
- If you see import errors, check your working directory and PYTHONPATH.

## Testing Price Fetching
To test price fetching and Supabase storage:
```bash
python test_fetcher_small.py
```

## License
This project is for educational and personal use. Please respect any API rate limits when integrating real data sources. 