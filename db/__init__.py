from flask_sqlalchemy import SQLAlchemy
from .models import db, Zone, Setting, ASSET_MODELS, COTBase, CSIData, PulseScore, EndogenousFactor, ExogenousFactor
from datetime import datetime, date
import random
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('config.env')

def init_db(app):
    # Use Supabase PostgreSQL database
    database_url = os.getenv('DATABASE_URL')
    if database_url:
        app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    else:
        # Fallback to SQLite if no DATABASE_URL is provided
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///forex_dashboard.db'
    
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
    }
    
    db.init_app(app)
    
    with app.app_context():
        db.create_all()
        # add_sample_data() # Disabled to prevent conflict with new schema/real data

def add_sample_data():
    """Add sample data for testing the dashboard"""
    
    # Add sample zones
    if Zone.query.count() == 0:
        sample_zones = [
            Zone(pair='EURUSD', type='Supply', low=1.1000, high=1.1050, sl=1.1100, tp=1.0900),
            Zone(pair='EURUSD', type='Demand', low=1.0850, high=1.0900, sl=1.0800, tp=1.1000),
            Zone(pair='GBPUSD', type='Supply', low=1.2500, high=1.2550, sl=1.2600, tp=1.2400),
            Zone(pair='GBPUSD', type='Demand', low=1.2350, high=1.2400, sl=1.2300, tp=1.2500),
            Zone(pair='USDJPY', type='Supply', low=150.00, high=150.50, sl=151.00, tp=149.00),
            Zone(pair='USDJPY', type='Demand', low=148.50, high=149.00, sl=148.00, tp=150.00),
        ]
        for zone in sample_zones:
            db.session.add(zone)
    
    # Add sample settings
    if Setting.query.count() == 0:
        sample_settings = [
            Setting(key='risk_amount', value='1000'),
            Setting(key='default_rr', value='1:1'),
            Setting(key='email_alerts', value='true'),
            Setting(key='telegram_alerts', value='false'),
        ]
        for setting in sample_settings:
            db.session.add(setting)
    
    # Add sample COT data
    # Add sample COT data - DEPRECATED (Split Tables)
    # if COTData.query.count() == 0:
    #     currencies = ['EUR', 'GBP', 'USD', 'JPY', 'AUD', 'CAD', 'CHF', 'NZD']
    #     for currency in currencies:
    #         pass
    
    # Add sample CSI data
    if CSIData.query.count() == 0:
        currencies = ['EUR', 'GBP', 'USD', 'JPY', 'AUD', 'CAD', 'CHF', 'NZD']
        timeframes = ['15m', '1h', '4h', '1day']
        for currency in currencies:
            for timeframe in timeframes:
                csi_data = CSIData(
                    currency=currency,
                    timestamp=datetime.utcnow(),
                    timeframe=timeframe,
                    strength=random.uniform(-100, 100),
                    is_extreme=random.choice([True, False])
                )
                db.session.add(csi_data)
    
    # Add sample Pulse scores
    if PulseScore.query.count() == 0:
        pairs = ['EURUSD', 'GBPUSD', 'USDJPY', 'AUDUSD', 'USDCAD', 'USDCHF', 'NZDUSD']
        timeframes = ['15m', '1h', '4h']
        lookback_days = [7, 14, 30, 60, 90]
        for pair in pairs:
            for timeframe in timeframes:
                for lookback in lookback_days:
                    pulse_data = PulseScore(
                        pair=pair,
                        timestamp=datetime.utcnow(),
                        timeframe=timeframe,
                        lookback_days=lookback,
                        score=random.uniform(-100, 100),
                        trend_direction=random.choice(['up', 'down', 'sideways'])
                    )
                    db.session.add(pulse_data)
    
    # Add sample endogenous factors
    if EndogenousFactor.query.count() == 0:
        currencies = ['EUR', 'GBP', 'USD', 'JPY', 'AUD', 'CAD', 'CHF', 'NZD']
        factor_types = ['policy_rate', 'inflation', 'gdp_growth', 'unemployment', 'current_account', 'fiscal_balance', 'pmi', 'ppi']
        for currency in currencies:
            for factor_type in factor_types:
                factor_data = EndogenousFactor(
                    currency=currency,
                    date=date.today(),
                    factor_type=factor_type,
                    value=random.uniform(0, 10),
                    previous_value=random.uniform(0, 10),
                    trend=random.choice(['stable', 'bullish', 'bearish']),
                    impact=random.choice(['positive', 'negative', 'neutral'])
                )
                db.session.add(factor_data)
    
    # Add sample exogenous factors
    if ExogenousFactor.query.count() == 0:
        sample_factors = [
            {
                'factor_name': 'Federal Reserve Policy',
                'description': 'Fed maintains hawkish stance on interest rates',
                'expected_impact': 'positive',
                'affected_currencies': 'USD,EUR,GBP,JPY'
            },
            {
                'factor_name': 'Global Trade Tensions',
                'description': 'Ongoing trade disputes between major economies',
                'expected_impact': 'negative',
                'affected_currencies': 'CNY,USD,EUR,JPY'
            },
            {
                'factor_name': 'Oil Price Volatility',
                'description': 'OPEC+ production cuts affecting oil prices',
                'expected_impact': 'positive',
                'affected_currencies': 'CAD,NOK,RUB'
            }
        ]
        
        for factor in sample_factors:
            exogenous_data = ExogenousFactor(
                factor_name=factor['factor_name'],
                date=date.today(),
                description=factor['description'],
                expected_impact=factor['expected_impact'],
                affected_currencies=factor['affected_currencies']
            )
            db.session.add(exogenous_data)
    
    db.session.commit() 