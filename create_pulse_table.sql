-- Create Pulse Scores Table for Pulse Analysis
-- Run this SQL in your Supabase SQL Editor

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

-- Enable Row Level Security (RLS) - optional
-- ALTER TABLE pulse_scores ENABLE ROW LEVEL SECURITY;

-- Create policy for anonymous access (if using RLS)
-- CREATE POLICY "Allow anonymous access to pulse_scores" ON pulse_scores
-- FOR ALL USING (true);

-- Verify the table was created
SELECT 
    table_name,
    column_name,
    data_type,
    is_nullable
FROM information_schema.columns 
WHERE table_name = 'pulse_scores'
ORDER BY ordinal_position; 