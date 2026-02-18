-- Create pulse_scores table for storing Pulse Analysis results
-- This table stores the scoring results from Pulse Analysis

CREATE TABLE IF NOT EXISTS pulse_scores (
    id SERIAL PRIMARY KEY,
    pair VARCHAR(20) NOT NULL,
    timeframe VARCHAR(10) NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    score DECIMAL(5, 2) NOT NULL,
    direction VARCHAR(10) NOT NULL,
    base_currency VARCHAR(3) NOT NULL,
    base_score INTEGER NOT NULL,
    quote_currency VARCHAR(3) NOT NULL,
    quote_score INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_pulse_scores_pair_timeframe 
ON pulse_scores (pair, timeframe);

CREATE INDEX IF NOT EXISTS idx_pulse_scores_timestamp 
ON pulse_scores (timestamp);

CREATE INDEX IF NOT EXISTS idx_pulse_scores_timeframe 
ON pulse_scores (timeframe);

-- Add comments for documentation
COMMENT ON TABLE pulse_scores IS 'Pulse Analysis scoring results';
COMMENT ON COLUMN pulse_scores.pair IS 'Currency pair (e.g., EUR/USD)';
COMMENT ON COLUMN pulse_scores.timeframe IS 'Time interval (1h, 4h, 1day)';
COMMENT ON COLUMN pulse_scores.timestamp IS 'Analysis timestamp';
COMMENT ON COLUMN pulse_scores.score IS 'Average score (base_score + quote_score) / 2';
COMMENT ON COLUMN pulse_scores.direction IS 'Trend direction (Bullish/Bearish)';
COMMENT ON COLUMN pulse_scores.base_currency IS 'Base currency (e.g., EUR)';
COMMENT ON COLUMN pulse_scores.base_score IS 'Score for base currency (+1/-1)';
COMMENT ON COLUMN pulse_scores.quote_currency IS 'Quote currency (e.g., USD)';
COMMENT ON COLUMN pulse_scores.quote_score IS 'Score for quote currency (+1/-1)';
COMMENT ON COLUMN pulse_scores.created_at IS 'Record creation timestamp'; 