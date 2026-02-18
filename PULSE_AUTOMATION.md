# Pulse Analysis Automation

## Overview

This document describes the automated Pulse Analysis data fetching system that has been implemented for your Forex Dashboard. The system automatically fetches and stores OHLCV data from Twelve Data API specifically for Pulse Analysis.

## 🎯 Scope

✅ **Pulse Analysis Only**: This automation is specifically designed for Pulse Analysis
✅ **Single Table**: Only operates on the `pulse_scores` table in Supabase
✅ **Specific Intervals**: Only supports 1h, 4h, 1day intervals
✅ **28 Major Pairs**: Includes all 28 major forex pairs
✅ **Rate Limited**: Respects Twelve Data API rate limits (8 calls/minute)

## 📊 Data Structure

### Supabase Table: `pulse_scores`

| Field | Type | Description |
|-------|------|-------------|
| id | serial | Primary key (auto-increment) |
| pair | string | Currency pair (e.g., "EUR/USD") |
| interval | string | Time interval (1h, 4h, 1day only) |
| datetime | timestamp | Candle timestamp |
| open | float | Opening price |
| high | float | Highest price |
| low | float | Lowest price |
| close | float | Closing price |
| volume | float | Trading volume |

### Unique Constraint
- `pair,interval,datetime` - Prevents duplicate candles

## 🔄 Automation Behavior

### 1️⃣ Initial Load
- **Trigger**: Manual (run once)
- **Data**: ~500 candles per pair/interval (~100 days)
- **Total Calls**: 84 API calls (28 pairs × 3 intervals)
- **Duration**: ~11 minutes (8 seconds delay between calls)
- **Action**: Populates pulse_scores table with historical data

### 2️⃣ Subsequent Updates
- **Trigger**: Automatic every 6 hours
- **Data**: Latest 5-10 candles per pair/interval
- **Total Calls**: 84 API calls
- **Duration**: ~11 minutes
- **Action**: Adds only new candles (deduplication via upsert)

### 3️⃣ Data Cleanup
- **Trigger**: During initial load
- **Action**: Deletes all rows with intervals not in [1h, 4h, 1day]
- **Purpose**: Prevents old unwanted timeframes from cluttering database

## 🚀 Getting Started

### Step 1: Create the Database Table
**Option A: Using the Python script**
```bash
cd forex_dashboard
python create_pulse_table.py
```

**Option B: Manual SQL (recommended)**
1. Go to your Supabase dashboard
2. Navigate to SQL Editor
3. Copy and paste the contents of `create_pulse_table.sql`
4. Run the SQL script

### Step 2: Test the System
```bash
python test_pulse_fetch.py
```

### Step 3: Run Initial Load
```bash
python run_pulse_initial.py
```

### Step 4: Start Dashboard
```bash
python app.py
```

## 📁 Files

### Core Implementation
- `scheduler/fetch_prices.py` - Main Pulse data fetching logic
- `scheduler/tasks.py` - Scheduler jobs for automation
- `run_pulse_initial.py` - Manual initial load script
- `test_pulse_fetch.py` - Test script for verification

### Key Functions

#### `fetch_pulse_price_data(pair, interval, lookback_days)`
- Fetches OHLCV data from Twelve Data API
- Validates interval is one of [1h, 4h, 1day]
- Returns list of candle dictionaries

#### `store_pulse_data_in_supabase(pair, interval, candles)`
- Stores data in pulse_scores table
- Uses upsert for deduplication
- Returns success/failure status

#### `cleanup_old_pulse_intervals()`
- Removes unwanted intervals from database
- Keeps only 1h, 4h, 1day data

#### `fetch_and_store_pulse_data_initial()`
- Initial load function
- Fetches ~100 days of data
- Includes cleanup and rate limiting

#### `fetch_and_store_pulse_data_update()`
- Update function for latest data
- Fetches ~7 days of recent data
- Includes rate limiting

## ⏱️ Rate Limiting

- **Twelve Data Free Plan**: 8 calls per minute
- **Implementation**: 8 seconds delay between calls
- **Total Calls per Cycle**: 84 (28 pairs × 3 intervals)
- **Estimated Duration**: ~11 minutes per cycle

## 🔧 Configuration

### Required Environment Variables (config.env)
```
TWELVE_DATA_API_KEY=your_twelve_data_api_key
SUPABASE_URL=your_supabase_project_url
SUPABASE_KEY=your_supabase_anon_key
```

### Scheduler Configuration
- **Update Frequency**: Every 6 hours
- **Job Function**: `update_pulse_data()`
- **Email Notifications**: Success/failure alerts

## 📈 Data Growth

### Initial Load
- **Pairs**: 28 major forex pairs
- **Intervals**: 1h, 4h, 1day
- **Candles per Pair/Interval**: ~500 (max available)
- **Total Records**: ~42,000 candles

### Ongoing Updates
- **Frequency**: Every 6 hours
- **New Candles**: 5-10 per pair/interval
- **Growth**: ~1,260 new candles per update
- **No Overwrites**: Only new data is inserted

## 🛠️ Troubleshooting

### Common Issues

1. **API Rate Limit Exceeded**
   - Solution: System automatically delays 8 seconds between calls
   - Check: Twelve Data API key is valid

2. **Supabase Connection Failed**
   - Solution: Verify SUPABASE_URL and SUPABASE_KEY in config.env
   - Check: Supabase project is active

3. **No Data Fetched**
   - Solution: Check TWELVE_DATA_API_KEY is valid
   - Check: Internet connection is stable

4. **Duplicate Data**
   - Solution: System uses upsert with unique constraint
   - Check: No manual data insertion

### Testing Commands

```bash
# Test small subset
python test_pulse_fetch.py

# Run initial load
python run_pulse_initial.py

# Check scheduler
python app.py
```

## 📊 Monitoring

### Log Messages
- `INFO`: Successful data fetching and storage
- `WARNING`: Rate limiting, missing credentials
- `ERROR`: API failures, database errors

### Email Notifications
- **Success**: Initial load completion
- **Partial Failure**: Some pairs/intervals failed
- **Complete Failure**: All data fetching failed

## 🎯 Benefits

1. **Automated**: No manual intervention required
2. **Reliable**: Rate limiting and error handling
3. **Efficient**: Only fetches new data
4. **Clean**: Removes unwanted intervals
5. **Scalable**: Handles all 28 pairs and 3 intervals
6. **Monitored**: Email notifications and logging

## 🔮 Future Enhancements

- Real-time data streaming
- Additional technical indicators
- Advanced Pulse Analysis algorithms
- WebSocket connections for live updates
- Custom interval support (if needed)

---

**Status**: ✅ Production Ready

The Pulse Analysis automation is fully implemented and ready for production use. The system will automatically maintain clean, up-to-date OHLCV data for all Pulse Analysis requirements. 