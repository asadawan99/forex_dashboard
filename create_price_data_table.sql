-- Create price_data table for storing raw OHLCV candle data
-- This table stores the actual price data fetched from Twelve Data API

CREATE TABLE IF NOT EXISTS price_data (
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

-- Create unique constraint to prevent duplicates
-- This ensures we don't store the same candle data twice
CREATE UNIQUE INDEX IF NOT EXISTS idx_price_data_unique 
ON price_data (pair, interval, datetime);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_price_data_pair_interval 
ON price_data (pair, interval);

CREATE INDEX IF NOT EXISTS idx_price_data_datetime 
ON price_data (datetime);

CREATE INDEX IF NOT EXISTS idx_price_data_interval 
ON price_data (interval);

-- Add comments for documentation
COMMENT ON TABLE price_data IS 'Raw OHLCV candle data from Twelve Data API';
COMMENT ON COLUMN price_data.pair IS 'Currency pair (e.g., EUR/USD)';
COMMENT ON COLUMN price_data.interval IS 'Time interval (1h, 4h, 1day)';
COMMENT ON COLUMN price_data.datetime IS 'Candle timestamp';
COMMENT ON COLUMN price_data.open IS 'Opening price';
COMMENT ON COLUMN price_data.high IS 'Highest price';
COMMENT ON COLUMN price_data.low IS 'Lowest price';
COMMENT ON COLUMN price_data.close IS 'Closing price';
COMMENT ON COLUMN price_data.volume IS 'Trading volume';
COMMENT ON COLUMN price_data.created_at IS 'Record creation timestamp'; 