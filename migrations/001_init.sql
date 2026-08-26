-- Sessions: one row per user visit
CREATE TABLE IF NOT EXISTS sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    visitor_id VARCHAR(255) NOT NULL,
    ip_address VARCHAR(50),
    query_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    last_active TIMESTAMP DEFAULT NOW()
);

-- Queries: one row per analysis request
CREATE TABLE IF NOT EXISTS queries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(id),
    ticker VARCHAR(20) NOT NULL,
    question TEXT NOT NULL,
    answer TEXT,
    faithfulness_score FLOAT,
    answer_relevancy FLOAT,
    filing_type VARCHAR(20) DEFAULT '10-K',
    filing_year INTEGER,
    chunks_retrieved INTEGER,
    total_time_seconds FLOAT,
    status VARCHAR(50) DEFAULT 'processing',
    created_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP
);

-- Agent logs: one row per agent per query
CREATE TABLE IF NOT EXISTS agent_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    query_id UUID NOT NULL REFERENCES queries(id),
    agent_name VARCHAR(100) NOT NULL,
    status VARCHAR(50) DEFAULT 'pending',
    input_summary TEXT,
    output_summary TEXT,
    execution_time_seconds FLOAT,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);