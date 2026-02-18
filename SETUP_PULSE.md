# Pulse Analysis Setup Guide

## Quick Setup for Pulse Analysis Automation

### Step 1: Create the Database Table

**You need to create the `pulse_scores` table manually in Supabase:**

1. **Go to your Supabase Dashboard**
   - Visit: https://supabase.com/dashboard
   - Select your project

2. **Navigate to SQL Editor**
   - Click on "SQL Editor" in the left sidebar

3. **Create the Table**
   - Copy the entire contents of `create_pulse_table.sql`
   - Paste it into the SQL Editor
   - Click "Run" to execute the SQL

4. **Verify the Table**
   - Go to "Table Editor" in the left sidebar
   - You should see a new table called `pulse_scores`

### Step 2: Test the System

```bash
cd forex_dashboard
python test_pulse_fetch.py
```

This will test with a small subset of data (2 pairs, 1 interval).

### Step 3: Run Initial Load (Optional)

If the test works, you can run the full initial load:

```bash
python run_pulse_initial.py
```

**Warning**: This will make 84 API calls and take ~11 minutes.

### Step 4: Start the Dashboard

```bash
python app.py
```

The scheduler will automatically update Pulse data every 6 hours.

---

## Troubleshooting

### "Table does not exist" Error
- Make sure you created the `pulse_scores` table in Supabase
- Check that the SQL script ran successfully

### "Volume field error" 
- This is now fixed - the system handles missing volume data

### "API rate limit" Error
- The system automatically delays 8 seconds between calls
- Check your Twelve Data API key is valid

### "Supabase connection failed"
- Verify your SUPABASE_URL and SUPABASE_KEY in config.env
- Ensure your Supabase project is active

---

## SQL Script Contents

If you need the SQL commands, here they are:

```sql
-- Create the pulse_scores table
CREATE TABLE IF NOT EXISTS pulse_scores (
    id SERIAL PRIMARY KEY,
    pair VARCHAR(20) NOT NULL,
    interval VARCHAR(10) NOT NULL,
    datetime TIMESTAMP WITH TIME ZONE NOT NULL,
    open DECIMAL(15, 5) NOT NULL,
    high DECIMAL(15, 5) NOT NULL,
    low DECIMAL(15, 5) NOT NULL,
    close DECIMAL(15, 5) NOT NULL,
    volume DECIMAL(20, 5) NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create unique constraint to prevent duplicates
CREATE UNIQUE INDEX IF NOT EXISTS pulse_scores_unique_idx 
ON pulse_scores (pair, interval, datetime);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS pulse_scores_pair_interval_idx 
ON pulse_scores (pair, interval);

CREATE INDEX IF NOT EXISTS pulse_scores_datetime_idx 
ON pulse_scores (datetime DESC);
```

---

## What This Does

✅ **Creates a table** for storing Pulse Analysis OHLCV data
✅ **Supports 28 forex pairs** across 1h, 4h, 1day intervals  
✅ **Prevents duplicates** with unique constraints
✅ **Optimizes queries** with proper indexes
✅ **Handles missing data** gracefully

Once the table is created, the automation will work perfectly! 