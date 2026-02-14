-- Bookmarked tweets table: one row per (user, tweet).
-- Run this once via the create_tweets_table.py script (uses DB URL) or in Supabase Dashboard → SQL Editor.

CREATE TABLE IF NOT EXISTS bookmarked_tweets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    tweet_id TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (user_id, tweet_id)
);

CREATE INDEX IF NOT EXISTS idx_bookmarked_tweets_user_id ON bookmarked_tweets (user_id);
