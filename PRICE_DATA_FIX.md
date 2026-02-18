# Price Data Storage Fix

## Problem Fixed

✅ **Issue**: Raw OHLCV candle data was being incorrectly stored in the `pulse_scores` table.

✅ **Solution**: All raw candle data now goes into a dedicated `price_data` table, keeping `pulse_scores` for actual Pulse Analysis results only.

## Changes Made

### 1. Updated `forex_dashboard/scheduler/fetch_prices.py`

**Functions Updated:**
- `store_pulse_data_in_supabase()` → `store_price_data_in_supabase()`
- `cleanup_old_pulse_intervals()` → `cleanup_old_price_intervals()`
- `get_pulse_data_from_supabase()` → `get_price_data_from_supabase()`

**Key Changes:**
- ✅ All candle data now inserts into `price_data` table
- ✅ Deduplication by `(pair, interval, datetime)` constraint
- ✅ Cleanup function now works with `price_data` table
- ✅ No more writes to `pulse_scores` table for raw data

### 2. Created `forex_dashboard/create_price_data_table.sql`

**Table Schema:**
```sql
CREATE TABLE price_data (
    id SERIAL PRIMARY KEY,
    pair VARCHAR(20) NOT NULL,
    interval VARCHAR(10) NOT NULL,
    datetime TIMESTAMP WITH TIME ZONE NOT NULL,
    open DECIMAL(10, 5) NOT NULL,
    high DECIMAL(10, 5) NOT NULL,
    low DECIMAL(10, 5) NOT NULL,
    close DECIMAL(10, 5) NOT NULL,
    volume DECIMAL(15, 2) DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

**Indexes:**
- ✅ Unique index on `(pair, interval, datetime)` for deduplication
- ✅ Performance indexes for fast queries

### 3. Created `forex_dashboard/create_price_data_table.py`

**Purpose**: Helper script to create the `price_data` table in Supabase.

**Usage:**
```bash
python create_price_data_table.py
```

## Data Flow

### Before (Incorrect):
```
Twelve Data API → fetch_prices.py → pulse_scores table (❌ Wrong!)
```

### After (Correct):
```
Twelve Data API → fetch_prices.py → price_data table (✅ Correct!)
```

## Supported Intervals

✅ **Only these intervals are supported:**
- `1h` (1 Hour)
- `4h` (4 Hours) 
- `1day` (1 Day)

## Rate Limiting

✅ **Maintained**: 8 seconds delay between API calls to respect Twelve Data limits.

## Next Steps

1. **Create the price_data table:**
   ```bash
   python create_price_data_table.py
   ```

2. **Test the updated system:**
   ```bash
   python test_pulse_fetch.py
   ```

3. **Run initial data load:**
   ```bash
   python fetch_1day_only.py  # For 1day data only
   # OR
   python run_pulse_initial.py  # For all intervals
   ```

## Benefits

✅ **Proper Separation**: Raw data vs. analysis results are now properly separated

✅ **Deduplication**: Built-in duplicate prevention with unique constraints

✅ **Performance**: Optimized indexes for fast queries

✅ **Scalability**: Clean schema that can handle large amounts of price data

✅ **Maintainability**: Clear distinction between data storage and analysis

## Important Notes

- The `pulse_scores` table should now only contain Pulse Analysis results (scores, trends, etc.)
- Raw OHLCV data goes exclusively to the `price_data` table
- All existing functionality remains the same from a user perspective
- Rate limiting and error handling are preserved 