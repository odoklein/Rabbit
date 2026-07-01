CREATE TABLE IF NOT EXISTS jobs (
    id SERIAL PRIMARY KEY,
    keyword VARCHAR(255) NOT NULL,
    location VARCHAR(255) NOT NULL,
    radius INTEGER DEFAULT 5000,
    max_results INTEGER DEFAULT 100,
    status VARCHAR(50) DEFAULT 'en_attente',
    scrapyd_job_id VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    records_found INTEGER DEFAULT 0,
    error_message TEXT
);

CREATE TABLE IF NOT EXISTS results (
    id SERIAL PRIMARY KEY,
    job_id INTEGER REFERENCES jobs(id) ON DELETE CASCADE,
    place_id VARCHAR(255) UNIQUE NOT NULL,
    name TEXT,
    category VARCHAR(255),
    address TEXT,
    phone VARCHAR(50),
    website TEXT,
    rating REAL,
    review_count INTEGER,
    lat DOUBLE PRECISION,
    lng DOUBLE PRECISION,
    google_maps_url TEXT,
    raw_data JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS settings (
    key VARCHAR(100) PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_results_job_id ON results(job_id);
CREATE INDEX IF NOT EXISTS idx_results_place_id ON results(place_id);
CREATE INDEX IF NOT EXISTS idx_results_category ON results(category);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at DESC);
