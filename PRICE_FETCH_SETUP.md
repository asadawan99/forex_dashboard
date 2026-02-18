# Price Data Fetching Setup Guide

This guide will help you set up the automated price data fetching system for your Forex Dashboard.

## Prerequisites

1. **Twelve Data API Key**: You already have this: `bbd391a95b6946799ae05835ef1a3b17`
2. **Supabase Account**: Create a free account at [supabase.com](https://supabase.com)
3. **Python Environment**: Make sure you have Python 3.7+ installed

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Set Up Supabase

1. **Create a new Supabase project**
2. **Create the price_data table** with this SQL:

```sql
CREATE TABLE price_data (
    id BIGSERIAL PRIMARY KEY,
    pair VARCHAR(10) NOT NULL,
    interval VARCHAR(5) NOT NULL,
    datetime TIMESTAMP WITH TIME ZONE NOT NULL,
    open DECIMAL(10, 5) NOT NULL,
    high DECIMAL(10, 5) NOT NULL,
    low DECIMAL(10, 5) NOT NULL,
    close DECIMAL(10, 5) NOT NULL,
    volume DECIMAL(15, 2) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create unique constraint to prevent duplicates
CREATE UNIQUE INDEX idx_price_data_unique 
ON price_data (pair, interval, datetime);
```

3. **Get your Supabase credentials**:
   - Go to Settings > API
   - Copy the "Project URL" and "anon public" key

## Step 3: Configure Environment Variables

1. **Copy the template**:
   ```bash
   cp env_template.txt .env
   ```

2. **Edit .env file** with your actual values:
   ```env
   # Twelve Data API Configuration
   TWELVE_DATA_API_KEY=bbd391a95b6946799ae05835ef1a3b17

   # Supabase Configuration
   SUPABASE_URL=https://your-project-id.supabase.co
   SUPABASE_KEY=your_anon_key_here

   # Email Configuration (optional)
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your_email@gmail.com
   SMTP_PASS=your_app_password_here
   ```

## Step 4: Test the System

### Test Price Fetching

```bash
cd forex_dashboard
python -m scheduler.fetch_prices
```

This will:
- Fetch 7 days of 4h data for all 28 forex pairs
- Store the data in your Supabase table
- Show results for each pair

### Test Scheduler Integration

```bash
python app.py
```

The scheduler will:
- Run price checks every 5 minutes
- Update price data daily at 6 AM
- Clean up old data daily at 2 AM

## Step 5: Monitor Data

Check your Supabase dashboard to see the stored data:

1. Go to your Supabase project
2. Navigate to Table Editor
3. Select the `price_data` table
4. You should see OHLCV data for all pairs

## Troubleshooting

### Common Issues

1. **API Rate Limits**: Twelve Data free tier has limits. The system handles this gracefully.

2. **Supabase Connection**: Make sure your URL and key are correct.

3. **Missing Data**: Some pairs might not have data available. The system logs these issues.

### Logs

Check the console output for detailed logs:
- ✅ Successful fetches
- ❌ Failed fetches with error messages
- 📊 Summary statistics

## Manual Testing

You can test individual functions:

```python
from scheduler.fetch_prices import fetch_price_data, store_price_data_in_supabase

# Test fetching data for one pair
candles = fetch_price_data("EUR/USD", "4h", 7)
print(f"Fetched {len(candles)} candles")

# Test storing data
success = store_price_data_in_supabase("EUR/USD", "4h", candles)
print(f"Stored successfully: {success}")
```

## Next Steps

Once the price data is flowing, you can:
1. Use the data in your Pulse Analysis calculations
2. Create charts and visualizations
3. Implement real-time price monitoring
4. Add more sophisticated analysis features

## Support

If you encounter issues:
1. Check the logs for error messages
2. Verify your API key and Supabase credentials
3. Test with a single pair first
4. Check your internet connection 