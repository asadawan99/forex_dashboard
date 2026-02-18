from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Zone(db.Model):
    """Supply and demand zones for forex pairs"""
    id = db.Column(db.Integer, primary_key=True)
    pair = db.Column(db.String(10), nullable=False)
    type = db.Column(db.String(10), nullable=False)  # supply/demand
    low = db.Column(db.Float, nullable=False)
    high = db.Column(db.Float, nullable=False)
    sl = db.Column(db.Float)
    tp = db.Column(db.Float)
    created = db.Column(db.DateTime, default=datetime.utcnow)
    updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Alert(db.Model):
    """Price alerts when entering zones"""
    id = db.Column(db.Integer, primary_key=True)
    pair = db.Column(db.String(10), nullable=False)
    zone_id = db.Column(db.Integer, db.ForeignKey('zone.id'))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    entry_price = db.Column(db.Float)
    sl = db.Column(db.Float)
    tp = db.Column(db.Float)
    position_size = db.Column(db.Float)
    status = db.Column(db.String(20), default='active')  # active, closed, cancelled

class Setting(db.Model):
    """User settings and configuration"""
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(50), unique=True)
    value = db.Column(db.String(200))

class COTBase(db.Model):
    """Abstract Base Class for COT Data"""
    __abstract__ = True
    id = db.Column(db.Integer, primary_key=True)
    currency = db.Column(db.String(10), nullable=False) # Redundant but useful
    date = db.Column(db.Date, nullable=False)
    
    # Raw Data
    open_interest = db.Column(db.Integer)
    non_commercial_long = db.Column(db.Integer)
    non_commercial_short = db.Column(db.Integer)
    non_commercial_spread = db.Column(db.Integer)
    commercial_long = db.Column(db.Integer)
    commercial_short = db.Column(db.Integer)
    non_reportable_long = db.Column(db.Integer) # Small Traders
    non_reportable_short = db.Column(db.Integer) # Small Traders
    
    # Net Positions
    net_non_commercial = db.Column(db.Integer)
    net_commercial = db.Column(db.Integer)
    net_non_reportable = db.Column(db.Integer)
    
    # Weekly Changes (Delta)
    oi_change = db.Column(db.Integer)
    non_commercial_long_change = db.Column(db.Integer)
    non_commercial_short_change = db.Column(db.Integer)
    net_non_commercial_change = db.Column(db.Integer)
    commercial_long_change = db.Column(db.Integer)
    commercial_short_change = db.Column(db.Integer)
    net_commercial_change = db.Column(db.Integer)
    non_reportable_long_change = db.Column(db.Integer)
    non_reportable_short_change = db.Column(db.Integer)
    net_non_reportable_change = db.Column(db.Integer)
    
    # Percentages of Open Interest
    nc_long_pct = db.Column(db.Float)
    nc_short_pct = db.Column(db.Float)
    comm_long_pct = db.Column(db.Float)
    comm_short_pct = db.Column(db.Float)
    
    # Indices & Oscillators (3-Year Lookback for Indexes)
    cot_index_nc_3yr = db.Column(db.Float) # Stochastic of Net NC
    cot_index_comm_3yr = db.Column(db.Float) # Stochastic of Net Comm
    wilco_index_mult = db.Column(db.String(20)) 
    wilco_index_nc = db.Column(db.Float) 
    wilco_index_comm = db.Column(db.Float)
    
    # RSI (on Net Non-Commercials)
    cot_rsi_13 = db.Column(db.Float)
    cot_rsi_26 = db.Column(db.Float)
    cot_rsi_52 = db.Column(db.Float)
    
    # Moving Averages & Signals
    net_nc_4wk_avg = db.Column(db.Float)
    net_nc_13wk_avg = db.Column(db.Float)
    flip_signal = db.Column(db.String(20)) # "Bullish Flip", "Bearish Flip"
    
    # Legacy / Summary Fields
    index_26w = db.Column(db.Float) 
    index_52w = db.Column(db.Float) 
    bias = db.Column(db.String(20))  # bullish, bearish, neutral
    momentum = db.Column(db.String(20))  # strong, weak, neutral

# Individual Tables
class CotEur(COTBase): __tablename__ = 'cot_eur'
class CotGbp(COTBase): __tablename__ = 'cot_gbp'
class CotJpy(COTBase): __tablename__ = 'cot_jpy'
class CotChf(COTBase): __tablename__ = 'cot_chf'
class CotCad(COTBase): __tablename__ = 'cot_cad'
class CotAud(COTBase): __tablename__ = 'cot_aud'
class CotNzd(COTBase): __tablename__ = 'cot_nzd'
class CotBtc(COTBase): __tablename__ = 'cot_btc'
class CotEth(COTBase): __tablename__ = 'cot_eth'
class CotSp500(COTBase): __tablename__ = 'cot_sp500'
class CotNas100(COTBase): __tablename__ = 'cot_nas100'
class CotUsd(COTBase): __tablename__ = 'cot_usd'
class CotGold(COTBase): __tablename__ = 'cot_gold'
class CotSilver(COTBase): __tablename__ = 'cot_silver'

# Mapping for easy access
ASSET_MODELS = {
    'EUR': CotEur,
    'GBP': CotGbp,
    'JPY': CotJpy,
    'CHF': CotChf,
    'CAD': CotCad,
    'AUD': CotAud,
    'NZD': CotNzd,
    'BTC': CotBtc,
    'ETH': CotEth,
    'SP500': CotSp500,
    'NAS100': CotNas100,
    'USD': CotUsd,
    'GOLD': CotGold,
    'SILVER': CotSilver
}

class CSIData(db.Model):
    """Currency Strength Index data"""
    id = db.Column(db.Integer, primary_key=True)
    currency = db.Column(db.String(10), nullable=False)
    csi_timestamp = db.Column(db.DateTime, nullable=False)
    timeframe = db.Column(db.String(10), nullable=False)  # 15m, 1h, 4h, 1day
    strength = db.Column(db.Float)

class PulseScore(db.Model):
    """Trend strength scores for currency pairs"""
    id = db.Column(db.Integer, primary_key=True)
    pair = db.Column(db.String(10), nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False)
    timeframe = db.Column(db.String(10), nullable=False)  # 15m, 1h, 4h
    lookback_days = db.Column(db.Integer, nullable=False)  # 7, 14, 30, 60, 90
    score = db.Column(db.Float)
    trend_direction = db.Column(db.String(10))  # up, down, sideways

class EndogenousFactor(db.Model):
    """Economic factors for each currency"""
    id = db.Column(db.Integer, primary_key=True)
    currency = db.Column(db.String(10), nullable=False)
    date = db.Column(db.Date, nullable=False)
    factor_type = db.Column(db.String(50), nullable=False)  # policy_rate, inflation, gdp, etc.
    value = db.Column(db.Float)
    previous_value = db.Column(db.Float)
    trend = db.Column(db.String(20))  # stable, bullish, bearish
    impact = db.Column(db.String(20))  # positive, negative, neutral

class ExogenousFactor(db.Model):
    """Global factors affecting all currencies"""
    id = db.Column(db.Integer, primary_key=True)
    factor_name = db.Column(db.String(100), nullable=False)
    date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text)
    expected_impact = db.Column(db.String(20))  # positive, negative, neutral
    affected_currencies = db.Column(db.String(200))  # comma-separated list
    status = db.Column(db.String(20), default='active')  # active, resolved, cancelled

class PriceData(db.Model):
    """Historical price data for forex pairs"""
    id = db.Column(db.Integer, primary_key=True)
    pair = db.Column(db.String(10), nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False)
    open = db.Column(db.Float)
    high = db.Column(db.Float)
    low = db.Column(db.Float)
    close = db.Column(db.Float)
    volume = db.Column(db.Float) 