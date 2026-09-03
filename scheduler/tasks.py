from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
import requests
import random
from db.models import Zone, Alert, PriceData
from alerts.email import send_email_alert
from flask import current_app
from .fetch_prices import fetch_and_store_all_pairs
from .pulse_analyzer import run_pulse_analysis
from .fetch_cot import update_cot_data

def dummy_price_check():
    """Check if prices enter zones and generate alerts"""
    print(f"[{datetime.now()}] Running price check...")
    
    with current_app.app_context():
        # Get all zones
        zones = Zone.query.all()
        
        # Simulate price data (replace with real API call)
        current_prices = {
            'EURUSD': 1.1020,
            'GBPUSD': 1.2520,
            'USDJPY': 149.80,
            'AUDUSD': 0.6580,
            'USDCAD': 1.3520,
            'USDCHF': 0.8920,
            'NZDUSD': 0.6120
        }
        
        for zone in zones:
            if zone.pair in current_prices:
                current_price = current_prices[zone.pair]
                
                # Check if price enters zone
                if zone.type == 'Supply' and current_price >= zone.low and current_price <= zone.high:
                    create_alert(zone, current_price, 'entered_supply')
                elif zone.type == 'Demand' and current_price >= zone.low and current_price <= zone.high:
                    create_alert(zone, current_price, 'entered_demand')

def create_alert(zone, current_price, alert_type):
    """Create an alert when price enters a zone"""
    # Check if alert already exists for this zone
    existing_alert = Alert.query.filter(
        Alert.zone_id == zone.id,
        Alert.status == 'active'
    ).first()
    
    if not existing_alert:
        # Calculate position size (simplified)
        risk_amount = 1000  # Get from settings
        entry_price = zone.high if zone.type == 'Supply' else zone.low
        sl_price = zone.sl
        position_size = calculate_position_size(risk_amount, entry_price, sl_price)
        
        # Create new alert
        alert = Alert(
            pair=zone.pair,
            zone_id=zone.id,
            entry_price=current_price,
            sl=zone.sl,
            tp=zone.tp,
            position_size=position_size,
            status='active'
        )
        
        from db.models import db
        db.session.add(alert)
        db.session.commit()
        
        # Send email alert
        send_email_alert(
            to_email="trader@example.com",
            subject=f"Price Alert: {zone.pair} entered {zone.type} zone",
            message=f"""
            Pair: {zone.pair}
            Zone Type: {zone.type}
            Entry Price: {current_price:.4f}
            Stop Loss: {zone.sl:.4f}
            Take Profit: {zone.tp:.4f}
            Position Size: {position_size:.2f}
            Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            """
        )
        
        print(f"Alert created for {zone.pair} at {current_price}")

def calculate_position_size(risk_amount, entry_price, sl_price):
    """Calculate position size based on risk management"""
    if not entry_price or not sl_price:
        return 0
    
    risk_per_pip = abs(entry_price - sl_price)
    if risk_per_pip == 0:
        return 0
    
    position_size = risk_amount / risk_per_pip
    return round(position_size, 2)

def update_pulse_data():
    """Update Pulse Analysis data from Twelve Data API and store in Supabase pulse_scores table"""
    print(f"[{datetime.now()}] Updating Pulse Analysis data from Twelve Data API...")
    
    try:
        # Run pulse analysis for all timeframes
        timeframes = ['1h', '4h', '1day']
        results = {}
        for tf in timeframes:
            res = run_pulse_analysis(tf)
            results[tf] = res
        
        # Log results
        successful = sum(res.get('successful', 0) for res in results.values() if isinstance(res, dict))
        total = sum(res.get('total_pairs', 0) for res in results.values() if isinstance(res, dict))
        print(f"[{datetime.now()}] Pulse data update completed: {successful}/{total} pairs/intervals successful")
        
        # Send email notification if there are failures
        if successful < total:
            send_email_alert(
                to_email="trader@example.com",
                subject="Pulse Data Update - Some Failures",
                message=f"""
                Pulse Analysis data update completed with some failures.
                
                Successful: {successful}/{total} pairs/intervals
                Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                """
            )
            
    except Exception as e:
        print(f"[{datetime.now()}] Error updating Pulse data: {e}")
        # Send error notification
        send_email_alert(
            to_email="trader@example.com",
            subject="Pulse Data Update - Error",
            message=f"""
            Error occurred during Pulse Analysis data update.
            
            Error: {str(e)}
            Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            """
        )

def initial_pulse_data_load():
    """Initial load of Pulse Analysis data (run once manually)"""
    print(f"[{datetime.now()}] Starting initial Pulse Analysis data load...")
    
    try:
        # Run pulse analysis for all timeframes
        timeframes = ['1h', '4h', '1day']
        results = {}
        for tf in timeframes:
            res = run_pulse_analysis(tf)
            results[tf] = res
        
        # Log results
        successful = sum(res.get('successful', 0) for res in results.values() if isinstance(res, dict))
        total = sum(res.get('total_pairs', 0) for res in results.values() if isinstance(res, dict))
        print(f"[{datetime.now()}] Initial Pulse data load completed: {successful}/{total} pairs/intervals successful")
        
        # Send email notification
        send_email_alert(
            to_email="trader@example.com",
            subject="Initial Pulse Data Load - Complete",
            message=f"""
            Initial Pulse Analysis data load completed.
            
            Successful: {successful}/{total} pairs/intervals
            Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            """
        )
            
    except Exception as e:
        print(f"[{datetime.now()}] Error during initial Pulse data load: {e}")
        # Send error notification
        send_email_alert(
            to_email="trader@example.com",
            subject="Initial Pulse Data Load - Error",
            message=f"""
            Error occurred during initial Pulse Analysis data load.
            
            Error: {str(e)}
            Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            """
        )

def cleanup_old_data():
    """Clean up old data to keep database manageable"""
    print(f"[{datetime.now()}] Cleaning up old data...")
    
    with current_app.app_context():
        # Remove price data older than 30 days
        cutoff_date = datetime.utcnow() - timedelta(days=30)
        PriceData.query.filter(PriceData.timestamp < cutoff_date).delete()
        
        # Remove resolved alerts older than 7 days
        cutoff_date = datetime.utcnow() - timedelta(days=7)
        Alert.query.filter(
            Alert.status == 'resolved',
            Alert.timestamp < cutoff_date
        ).delete()
        
        from db.models import db
        db.session.commit()

def update_price_data():
    """Update price_data table from Twelve Data API (all pairs/intervals)"""
    print(f"[{datetime.now()}] Updating price_data table from Twelve Data API...")
    try:
        fetch_and_store_all_pairs()
        print(f"[{datetime.now()}] price_data update completed.")
    except Exception as e:
        print(f"[{datetime.now()}] Error updating price_data: {e}")

def start_scheduler(app=None):
    """Start the background scheduler for price_data updates"""
    scheduler = BackgroundScheduler()
    # Price data update every 6 hours
    scheduler.add_job(update_price_data, 'interval', hours=6)
    
    # COT Data Update (Weekly, Friday 23:00 UTC)
    # The CFTC report is usually released Friday afternoon (approx 3:30 PM ET)
    scheduler.add_job(update_cot_data, 'cron', day_of_week='fri', hour=23, minute=0, args=[app])
    
    scheduler.start()
    print("Scheduler started successfully. price_data will be updated every 6 hours.")

# Manual trigger for testing
if __name__ == "__main__":
    update_price_data() 