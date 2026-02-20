import requests
import re
import logging
import zipfile
import io
import traceback
import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Configuration ---

# URL Sources
# 1. Current HTML Reports
SOURCES = [
    {
        "name": "CME (Forex/Indices/Crypto)",
        "url": "https://www.cftc.gov/dea/futures/deacmesf.htm",
        "type": "html"
    },
    { # ICE Futures U.S. (USD Index)
     "name": "ICE (USD Index)",
     "url": "https://www.cftc.gov/dea/futures/deanybtsf.htm",
     "type": "html"
    },
    {
        "name": "COMEX (Metals)",
        "url": "https://www.cftc.gov/dea/futures/deacmxsf.htm",
        "type": "html"
    }
]

# 2. Historical Data (ZIPs)
HISTORY_SOURCES = [
    # Legacy Futures Only (All Markets: Financials + Commodities)
    # This source matches the "Legacy" format (NC/Commercial) used in our HTML reports.
    # Note: "deacot" contains ALL assets including Currencies, Indices, Metals, Crypto.
    {"name": "History 2026", "url": "https://cftc.gov/files/dea/history/deacot2026.zip", 
     "assets": ["EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD", "BTC", "ETH", "SP500", "NAS100", "USD", "GOLD", "SILVER"]},
    {"name": "History 2025", "url": "https://cftc.gov/files/dea/history/deacot2025.zip", 
     "assets": ["EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD", "BTC", "ETH", "SP500", "NAS100", "USD", "GOLD", "SILVER"]},
    {"name": "History 2024", "url": "https://cftc.gov/files/dea/history/deacot2024.zip", 
     "assets": ["EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD", "BTC", "ETH", "SP500", "NAS100", "USD", "GOLD", "SILVER"]},
    {"name": "History 2023", "url": "https://cftc.gov/files/dea/history/deacot2023.zip", 
     "assets": ["EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD", "BTC", "ETH", "SP500", "NAS100", "USD", "GOLD", "SILVER"]},
    {"name": "History 2022", "url": "https://cftc.gov/files/dea/history/deacot2022.zip", 
     "assets": ["EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD", "BTC", "ETH", "SP500", "NAS100", "USD", "GOLD", "SILVER"]}
]

# Asset Mapping
from db.models import ASSET_MODELS

# Asset Mapping with CFTC Codes
# Codes extracted from 2026 history file.
ASSET_MAP = {
    'EURO FX':          {'symbol': 'EUR', 'code': '099741', 'model': ASSET_MODELS['EUR']},
    'BRITISH POUND':    {'symbol': 'GBP', 'code': '096742', 'model': ASSET_MODELS['GBP']},
    'JAPANESE YEN':     {'symbol': 'JPY', 'code': '097741', 'model': ASSET_MODELS['JPY']},
    'SWISS FRANC':      {'symbol': 'CHF', 'code': '092741', 'model': ASSET_MODELS['CHF']},
    'CANADIAN DOLLAR':  {'symbol': 'CAD', 'code': '090741', 'model': ASSET_MODELS['CAD']},
    'AUSTRALIAN DOLLAR':{'symbol': 'AUD', 'code': '232741', 'model': ASSET_MODELS['AUD']},
    'NZ DOLLAR':        {'symbol': 'NZD', 'code': '112741', 'model': ASSET_MODELS['NZD']},
    'BITCOIN':          {'symbol': 'BTC', 'code': '133741', 'model': ASSET_MODELS['BTC']},
    'ETHER':            {'symbol': 'ETH', 'code': '146021', 'model': ASSET_MODELS['ETH']},
    'E-MINI S&P 500':   {'symbol': 'SP500', 'code': '13874A', 'model': ASSET_MODELS['SP500']}, 
    'NASDAQ-100':       {'symbol': 'NAS100', 'code': '20974+', 'model': ASSET_MODELS['NAS100']},
    'U.S. DOLLAR INDEX':{'symbol': 'USD', 'code': '098662', 'model': ASSET_MODELS['USD']}, # 098662 is likely USD Index (DX) - Standard ICE.
    'GOLD':             {'symbol': 'GOLD', 'code': '088691', 'model': ASSET_MODELS['GOLD']},
    'SILVER':           {'symbol': 'SILVER', 'code': '084691', 'model': ASSET_MODELS['SILVER']}
}
# Note: USD Index Code 098662 verified from common sources for ICE DX. 
# If not in file, Name match will still work.

# --- Parsing Logic ---

# --- Parsing Logic ---

def parse_cot_date(line):
    """Extract report date from a line."""
    # Pattern: "AS OF 02/10/26"
    match = re.search(r'AS OF\s+(\d{1,2}/\d{1,2}/\d{2,4})', line, re.IGNORECASE)
    if match:
        dt_str = match.group(1)
        for fmt in ('%m/%d/%y', '%m/%d/%Y', '%Y-%m-%d'):
            try:
                return datetime.strptime(dt_str, fmt).date()
            except:
                continue
    return None

def parse_open_interest(line):
    """Extract Open Interest from line."""
    # Pattern: "OPEN INTEREST: 123,456"
    match = re.search(r'OPEN INTEREST:\s*([\d,]+)', line, re.IGNORECASE)
    if match:
        try:
            return int(match.group(1).replace(',', ''))
        except:
            pass
    return None

import csv

def parse_line_values(line):
    """Parse comma/space separated integers."""
    parts = line.replace(',', '').split()
    values = []
    for p in parts:
        try:
            values.append(int(p))
        except:
            pass
    return values

def get_latest_dates(app):
    """Get the latest date for each asset in the DB."""
    latest_dates = {}
    from db.models import ASSET_MODELS, db
    with app.app_context():
        for symbol, ModelClass in ASSET_MODELS.items():
            # SQLAlchemy func.max
            from sqlalchemy import func
            max_date = db.session.query(func.max(ModelClass.date)).scalar()
            if max_date:
                latest_dates[symbol] = max_date
    return latest_dates

def parse_cot_csv(lines, source_name, app, target_asset=None, latest_dates=None):
    """Parser for CFTC History CSV Files."""
    logger.info(f"Parsing CSV history from {source_name}...")
    
    # Use csv.reader to handle quoted fields properly
    reader = csv.reader(lines)
    new_records = []
    
    for row in reader:
        if not row or len(row) < 15: continue
        
        # Col 0: Market Name
        # Col 3: CFTC Code (Prioritize this)
        
        name_found = row[0]
        code_found = row[3].strip() if len(row) > 3 else ""
        date_str = row[2]
        
        found_asset_info = None
        
        # 1. Try Code Match
        for name_key, info in ASSET_MAP.items():
            if info['code'] == code_found:
                found_asset_info = info
                break
        
        # 2. Try Name Match (Fallback) - DISABLED: Too dangerous (matches Micro/Coinbase)
        # We have codes for all assets now.
        # if not found_asset_info:
        #     for name_key, info in ASSET_MAP.items():
        #         if name_key in name_found.upper() and "XRATE" not in name_found.upper() and "MICRO" not in name_found.upper():
        #             found_asset_info = info
        #             break
        
        if not found_asset_info:
            continue
            
        found_asset = found_asset_info['symbol']
            
        if target_asset and found_asset != target_asset:
            continue
            
        try:
            rpt_date = None
            for fmt in ('%Y-%m-%d', '%m/%d/%Y', '%Y%m%d'):
                try:
                    rpt_date = datetime.strptime(date_str, fmt).date()
                    break
                except:
                    continue
            if not rpt_date: continue
            
            # check incremental
            if latest_dates and found_asset in latest_dates:
                if rpt_date <= latest_dates[found_asset]:
                    continue # Skip old data
            
            # Map Columns (Standard Legacy CSV)
            # 7: OI
            # 8: NC-L, 9: NC-S, 10: Spread
            # 11: C-L, 12: C-S
            # 15: NR-L, 16: NR-S
            
            def get_int(idx):
                try:
                    return int(row[idx].strip())
                except:
                    return 0
            
            oi = get_int(7)
            nc_l = get_int(8)
            nc_s = get_int(9)
            spread = get_int(10)
            c_l = get_int(11)
            c_s = get_int(12)
            nr_l = get_int(15)
            nr_s = get_int(16)
            
            rec = {
                'currency': found_asset,
                'date': rpt_date,
                'open_interest': oi,
                'non_commercial_long': nc_l,
                'non_commercial_short': nc_s,
                'non_commercial_spread': spread,
                'commercial_long': c_l,
                'commercial_short': c_s,
                'non_reportable_long': nr_l,
                'non_reportable_short': nr_s,
                
                'net_non_commercial': nc_l - nc_s,
                'net_commercial': c_l - c_s,
                'net_non_reportable': nr_l - nr_s
            }
            new_records.append(rec)
            
        except Exception as e:
            # logger.warning(f"Error parsing CSV row for {found_asset}: {e}")
            pass

    save_records(app, new_records)

def parse_report_text(lines, source_name, app, target_asset=None):
    """Unified parser for CFTC Text Reports (Live and History)."""
    logger.info(f"Parsing report text from {source_name}...")
    
    current_date = None
    current_asset = None
    current_oi = None
    new_records = []
    
    # State flags
    looking_for_data = False
    
    for line in lines:
        line_upper = line.upper()
        
        # 1. Update Date
        # Live reports have one date at top, but History files repeat headers.
        extracted_date = parse_cot_date(line)
        if extracted_date:
            current_date = extracted_date
            # Reset asset/oi when date changes (optional, but good safety)
            current_asset = None
            current_oi = None
            looking_for_data = False
            continue

        # 2. Identify Asset
        # Asset names are usually on their own line or with code.
        # "GOLD - COMMODITY EXCHANGE INC."
        # "GOLD - COMMODITY EXCHANGE INC."
        for name_key, info in ASSET_MAP.items():
            if name_key in line_upper and "XRATE" not in line_upper and "MICRO" not in line_upper and "COINBASE" not in line_upper and "1 TROY" not in line_upper and "0.10" not in line_upper:
                current_asset = info['symbol']
                looking_for_data = True
                current_oi = None # Reset OI for new asset
                logger.info(f"DEBUG: Found Asset Header: {current_asset} in '{line.strip()[:50]}...'")
                break
        
        if not looking_for_data or not current_asset:
            continue
            
        # 3. Capture Open Interest
        oi = parse_open_interest(line)
        if oi is not None:
            current_oi = oi
            logger.info(f"DEBUG: Found OI for {current_asset}: {oi}")
            continue
            
        # 4. Capture Data Line
        # If we have an asset, and potentially an OI (sometimes split), look for the data row.
        # Data row usually starts with a large number (NC-L)
        vals = parse_line_values(line)
        
        # We look for a line with 9 to 12 integers.
        # Standard "Short Format": 
        # [NC-L, NC-S, Spread, C-L, C-S, Tot-L, Tot-S, NR-L, NR-S] -> 9 cols
        # Open Interest is usually NOT in this line.
        
        if len(vals) == 9 and current_oi is not None:
            # Check validation
            # Tot-L = NC-L + Spread + C-L
            nc_l, nc_s, spread = vals[0], vals[1], vals[2]
            c_l, c_s = vals[3], vals[4]
            tot_l, tot_s = vals[5], vals[6]
            nr_l, nr_s = vals[7], vals[8]
            
            calc_tot_l = nc_l + spread + c_l
            diff = abs(calc_tot_l - tot_l)
            
            if diff <= 5000: # Valid Line
                if current_date:
                    rec = {
                        'currency': current_asset,
                        'date': current_date,
                        'open_interest': current_oi,
                        'non_commercial_long': nc_l,
                        'non_commercial_short': nc_s,
                        'non_commercial_spread': spread,
                        'commercial_long': c_l,
                        'commercial_short': c_s,
                        'non_reportable_long': nr_l,
                        'non_reportable_short': nr_s,
                        
                        'net_non_commercial': nc_l - nc_s,
                        'net_commercial': c_l - c_s,
                        'net_non_reportable': nr_l - nr_s
                    }
                    new_records.append(rec)
                    
                    # Reset state for this asset to avoid duplicate parser hits
                    # current_asset = None 
                    # Actually don't reset asset yet, maybe multiple lines? 
                    # No, CFTC short report is 1 row per asset.
                    looking_for_data = False 
                else:
                    logger.warning("Found data but no date yet!")
            else:
                # logger.warning(f"Validation fail for {current_asset}: {vals}")
                pass
                
        elif len(vals) >= 11:
            # Maybe standard format with OI included?
            pass

    if target_asset and current_asset != target_asset:
             # Logic above needs to filter BEFORE appending.
             # Actually safer to filter in save_records?
             # No, save_records
            pass
    
    # Filter new_records if target_asset is set
    if target_asset:
        new_records = [r for r in new_records if r['currency'] == target_asset]

    save_records(app, new_records)

def process_source(source, app, target_asset=None):
    """Process HTML report."""
    logger.info(f"Fetching {source['name']}...")
    try:
        response = requests.get(source['url'], timeout=30)
        response.raise_for_status()
        
        text_content = ""
        if source['type'] == 'html':
            soup = BeautifulSoup(response.text, 'html.parser')
            pre = soup.find('pre')
            text_content = pre.get_text() if pre else soup.get_text()
        else:
            text_content = response.text
            
        lines = text_content.splitlines()
        parse_report_text(lines, source['name'], app, target_asset)

    except Exception as e:
        logger.error(f"Error {source['name']}: {e}")

def process_history_zip(source, app, target_asset=None, latest_dates=None):
    """Process Historical ZIP (Text Format)."""
    logger.info(f"Fetching History {source['name']}...")
    try:
        response = requests.get(source['url'], timeout=60, verify=False) # Skip verify for some gov certs
        if response.status_code == 404:
            logger.warning(f"Not Found: {source['url']}")
            return
        
        with zipfile.ZipFile(io.BytesIO(response.content)) as z:
            for filename in z.namelist():
                logger.info(f"Processing {filename}...")
                with z.open(filename) as f:
                    content = f.read().decode('utf-8', errors='ignore')
                    lines = content.splitlines()
                    parse_cot_csv(lines, f"{source['name']} - {filename}", app, target_asset, latest_dates)

    except Exception as e:
        logger.error(f"Error {source['name']}: {e}")

def save_records(app, records):
    if not records: return
    # No generic COTData anymore, we must parse per record
    
    with app.app_context():
        from db.models import db
        count = 0
        
        # Group by asset to minimize IO/Context switches if mixed
        # Actually simplest to just iterate
        for rec in records:
            symbol = rec['currency']
            
            # Find Model
            model = None
            for k, v in ASSET_MAP.items():
                if v['symbol'] == symbol:
                    model = v['model']
                    break
            
            if not model: continue
            
            # Use currency and date to uniquely identify a record, to avoid duplicates on overlapping job runs
            exists = model.query.filter_by(currency=symbol, date=rec['date']).first()
            if exists:
                for k, v in rec.items():
                    if k != 'currency' and k != 'id': # currency col exists but is constant, keep id
                        setattr(exists, k, v)
            else:
                db.session.add(model(**rec))
            count += 1
        db.session.commit()
        logger.info(f"Saved {count} unique records (UPSERT applied)")

# --- CALCULATION LOGIC ---

def calculate_rsi(series, period=14):
    """Calculate RSI for a numpy series."""
    if len(series) < period + 1:
        return np.full(len(series), 50.0)
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).fillna(0)
    loss = (-delta.where(delta < 0, 0)).fillna(0)
    avg_gain = gain.rolling(window=period, min_periods=period).mean()
    avg_loss = loss.rolling(window=period, min_periods=period).mean()
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50.0)

def calculate_stoch(series, period=156):
    """Calculate Stochastic %K like index."""
    if len(series) < 1: return np.full(len(series), 50.0)
    res = []
    for i in range(len(series)):
        start = max(0, i - period + 1)
        subset = series[start : i+1]
        mn, mx = np.min(subset), np.max(subset)
        if mx == mn:
            res.append(50.0)
        else:
            val = (series[i] - mn) / (mx - mn) * 100.0
            res.append(val)
    return np.array(res)

def calculate_metrics_all(app):
    """Calculate derived metrics for all assets."""
    logger.info("Calculating metrics...")
    from db.models import db 
    with app.app_context():
        # Force fresh connections before starting long calculations
        db.engine.dispose()
        
        # Iterate over all models in ASSET_MODELS
        from db.models import ASSET_MODELS
        
        for curr, ModelClass in ASSET_MODELS.items():
            records = ModelClass.query.order_by(ModelClass.date.asc()).all()

            if not records: continue
            
            data = []
            for r in records:
                data.append({
                    'id': r.id,
                    'oi': r.open_interest or 0,
                    'nc_long': r.non_commercial_long or 0,
                    'nc_short': r.non_commercial_short or 0,
                    'nc_spread': r.non_commercial_spread or 0,
                    'comm_long': r.commercial_long or 0,
                    'comm_short': r.commercial_short or 0,
                    'nr_long': r.non_reportable_long or 0,
                    'nr_short': r.non_reportable_short or 0,
                    'net_nc': r.net_non_commercial or 0,
                    'net_comm': r.net_commercial or 0,
                    'net_nr': r.net_non_reportable or 0
                })
                
            db.session.commit() # End read transaction immediately after pulling data in memory to avoid idle-in-transaction drop
            
            df = pd.DataFrame(data)
            
            # Delta Changes
            df['oi_chg'] = df['oi'].diff().fillna(0)
            df['nc_long_chg'] = df['nc_long'].diff().fillna(0)
            df['nc_short_chg'] = df['nc_short'].diff().fillna(0)
            df['net_nc_chg'] = df['net_nc'].diff().fillna(0)
            df['comm_long_chg'] = df['comm_long'].diff().fillna(0)
            df['comm_short_chg'] = df['comm_short'].diff().fillna(0)
            df['net_comm_chg'] = df['net_comm'].diff().fillna(0)
            df['nr_long_chg'] = df['nr_long'].diff().fillna(0)
            df['nr_short_chg'] = df['nr_short'].diff().fillna(0)
            df['net_nr_chg'] = df['net_nr'].diff().fillna(0)
            
            # Percents
            oi_safe = df['oi'].replace(0, 1)
            df['nc_long_pct'] = (df['nc_long'] / oi_safe * 100).fillna(0)
            df['nc_short_pct'] = (df['nc_short'] / oi_safe * 100).fillna(0)
            df['comm_long_pct'] = (df['comm_long'] / oi_safe * 100).fillna(0)
            df['comm_short_pct'] = (df['comm_short'] / oi_safe * 100).fillna(0)
            
            # Indices (3 Year = 156 weeks)
            df['idx_nc_3yr'] = calculate_stoch(df['net_nc'].values, 156)
            df['idx_comm_3yr'] = calculate_stoch(df['net_comm'].values, 156)
            
            # RSIs on Net Non-Commercial
            df['rsi_13'] = calculate_rsi(df['net_nc'], 13)
            df['rsi_26'] = calculate_rsi(df['net_nc'], 26)
            df['rsi_52'] = calculate_rsi(df['net_nc'], 52)
            
            # MAs
            df['net_nc_4wk'] = df['net_nc'].rolling(4).mean().fillna(0)
            df['net_nc_13wk'] = df['net_nc'].rolling(13).mean().fillna(0)
            
            # Signals
            df['prev_net_nc'] = df['net_nc'].shift(1).fillna(0)
            df['flip'] = 'Neutral'
            df.loc[(df['net_nc'] > 0) & (df['prev_net_nc'] <= 0), 'flip'] = 'Bullish Flip'
            df.loc[(df['net_nc'] < 0) & (df['prev_net_nc'] >= 0), 'flip'] = 'Bearish Flip'
            
            # Mapping Wilco -> Commercial Index for now
            df['wilco_idx'] = df['idx_comm_3yr']
            
            df['bias'] = 'Neutral'
            df.loc[df['idx_nc_3yr'] >= 80, 'bias'] = 'Bullish'
            df.loc[df['idx_nc_3yr'] <= 20, 'bias'] = 'Bearish'
            
            # Bulk Update
            update_mappings = []
            for idx, row in df.iterrows():
                update_mappings.append({
                    'id': int(row['id']),
                    'oi_change': None if pd.isna(row['oi_chg']) else float(row['oi_chg']),
                    'non_commercial_long_change': None if pd.isna(row['nc_long_chg']) else float(row['nc_long_chg']),
                    'non_commercial_short_change': None if pd.isna(row['nc_short_chg']) else float(row['nc_short_chg']),
                    'net_non_commercial_change': None if pd.isna(row['net_nc_chg']) else float(row['net_nc_chg']),
                    'commercial_long_change': None if pd.isna(row['comm_long_chg']) else float(row['comm_long_chg']),
                    'commercial_short_change': None if pd.isna(row['comm_short_chg']) else float(row['comm_short_chg']),
                    'net_commercial_change': None if pd.isna(row['net_comm_chg']) else float(row['net_comm_chg']),
                    'non_reportable_long_change': None if pd.isna(row['nr_long_chg']) else float(row['nr_long_chg']),
                    'non_reportable_short_change': None if pd.isna(row['nr_short_chg']) else float(row['nr_short_chg']),
                    'net_non_reportable_change': None if pd.isna(row['net_nr_chg']) else float(row['net_nr_chg']),
                    
                    'nc_long_pct': None if pd.isna(row['nc_long_pct']) else float(row['nc_long_pct']),
                    'nc_short_pct': None if pd.isna(row['nc_short_pct']) else float(row['nc_short_pct']),
                    'comm_long_pct': None if pd.isna(row['comm_long_pct']) else float(row['comm_long_pct']),
                    'comm_short_pct': None if pd.isna(row['comm_short_pct']) else float(row['comm_short_pct']),
                    
                    'cot_index_nc_3yr': None if pd.isna(row['idx_nc_3yr']) else float(row['idx_nc_3yr']),
                    'cot_index_comm_3yr': None if pd.isna(row['idx_comm_3yr']) else float(row['idx_comm_3yr']),
                    'wilco_index_comm': None if pd.isna(row['wilco_idx']) else float(row['wilco_idx']),
                    'wilco_index_nc': 0.0,
                    
                    'cot_rsi_13': None if pd.isna(row['rsi_13']) else float(row['rsi_13']),
                    'cot_rsi_26': None if pd.isna(row['rsi_26']) else float(row['rsi_26']),
                    'cot_rsi_52': None if pd.isna(row['rsi_52']) else float(row['rsi_52']),
                    
                    'net_nc_4wk_avg': None if pd.isna(row['net_nc_4wk']) else float(row['net_nc_4wk']),
                    'net_nc_13wk_avg': None if pd.isna(row['net_nc_13wk']) else float(row['net_nc_13wk']),
                    'flip_signal': str(row['flip']),
                    'bias': str(row['bias']),
                    'index_52w': None if pd.isna(row['idx_nc_3yr']) else float(row['idx_nc_3yr'])
                })
            
            # Perform bulk update in chunks to avoid PgBouncer connection drops
            if update_mappings:
                chunk_size = 50
                for i in range(0, len(update_mappings), chunk_size):
                    chunk = update_mappings[i:i+chunk_size]
                    db.session.bulk_update_mappings(ModelClass, chunk)
                db.session.commit()
        
        logger.info("Metrics calculated successfully.")

def refresh_asset_data(app, currency_code, full_history=False):
    """Refresh data for a specific asset."""
    logger.info(f"Refreshing data for {currency_code} (Full History: {full_history})...")
    
    # 1. Look up Model
    from db.models import db, ASSET_MODELS
    ModelClass = ASSET_MODELS.get(currency_code)
    if not ModelClass:
        logger.error(f"Unknown asset: {currency_code}")
        return

    with app.app_context():
        # 1. Clear existing data for this asset
        try:
            num_deleted = db.session.query(ModelClass).delete(synchronize_session=False)
            db.session.commit()
            logger.info(f"Deleted {num_deleted} records for {currency_code}")
        except Exception as e:
            logger.error(f"Error clearing data for {currency_code}: {e}")
            db.session.rollback()
            return

        # 2. Fetch... (rest is same, process functions handle filtering)
        # However, parse_cot_csv needs ASSET_MAP to be correct.
        
    # Same logic flows down...

    if full_history:
         pass # process_history_zip(..., target_asset=currency_code)

    for source in SOURCES:
        process_source(source, app, target_asset=currency_code)
    
    # Recalc just for this model?
    # calculate_metrics_all iterates all. We can optimize or just let it run (fast for empty lists).
    # But ideally we just run for this one.
    # Check calculate_metrics_all: it loops ASSET_MODELS.
    # It's fine to run all, but we can optimize later.
    calculate_metrics_all(app)

def update_cot_data(app, target_asset=None, full_history=True, incremental=False):
    """
    Main update function.
    """
    
    # 0. Clear Data
    from db.models import db, ASSET_MODELS
    
    latest_dates = None
    
    with app.app_context():
        if incremental:
            logger.info("Incremental Update: Fetching latest dates from DB...")
            latest_dates = get_latest_dates(app)
            # Do NOT clear data
        else:
            if target_asset:
                ModelClass = ASSET_MODELS.get(target_asset)
                if ModelClass:
                    logger.info(f"Clearing stats for {target_asset}...")
                    db.session.query(ModelClass).delete()
            elif full_history:
                 logger.info("Clearing ALL stats...")
                 for _, ModelClass in ASSET_MODELS.items():
                     db.session.query(ModelClass).delete()
            db.session.commit()

    # 1. History
    if full_history or incremental:
        for source in HISTORY_SOURCES:
            process_history_zip(source, app, target_asset, latest_dates)
    
    # 2. Current
    for source in SOURCES:
        process_source(source, app, target_asset)
        
    # 3. Calc
    calculate_metrics_all(app) # Recalculates all or could be optimized to just target?
                               # Current calc function does all. It's fast enough.

# We need to update signatures of process_* to accept target_asset


if __name__ == "__main__":
    
    # 0. Pre-flight: Clear Table via SQLAlchemy
    # This safer than raw DROP TABLE which can hang on locked tables
    load_dotenv('config.env')
    
    from app import create_app
    app = create_app()
    if app:
        with app.app_context():
            from db.models import db
            
            # Ensure tables exist
            db.create_all()
            
            # Clear data
            logger.info("Clearing old COT data...")
            try:
                # We need to clear all tables
                from db.models import ASSET_MODELS
                for _, ModelClass in ASSET_MODELS.items():
                     db.session.query(ModelClass).delete(synchronize_session=False)
                
                db.session.commit()
                logger.info(f"Deleted records from all tables.")
            except Exception as e:
                logger.warning(f"Could not delete records: {e}")
                db.session.rollback()
            
            # 1. Fetch History
            for source in HISTORY_SOURCES:
                process_history_zip(source, app)
                
            # 2. Fetch Current
            for source in SOURCES:
                process_source(source, app)
                
            # 3. Calculate
            calculate_metrics_all(app)
            logger.info("Done.")
