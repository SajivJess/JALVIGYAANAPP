-- JalvigyaanApp Database Schema for Supabase
-- Emergency Reports System with Media Storage

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "postgis";

-- Create enum types for better data consistency
CREATE TYPE report_status AS ENUM ('pending', 'in_progress', 'resolved', 'closed');
CREATE TYPE report_priority AS ENUM ('low', 'medium', 'high', 'critical');
CREATE TYPE media_type AS ENUM ('image', 'video', 'audio');
CREATE TYPE report_type AS ENUM ('marine_emergency', 'coastal_hazard', 'weather_alert', 'pollution', 'rescue_request', 'other');

-- Users table (if not using Supabase Auth)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_active BOOLEAN DEFAULT TRUE,
    profile_image_url TEXT,
    emergency_contact VARCHAR(20),
    location_permission BOOLEAN DEFAULT FALSE,
    notification_enabled BOOLEAN DEFAULT TRUE
);

-- Emergency Reports table
CREATE TABLE IF NOT EXISTS emergency_reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    
    -- Report basic info
    title VARCHAR(255) NOT NULL,
    description TEXT,
    report_type report_type NOT NULL DEFAULT 'other',
    status report_status DEFAULT 'pending',
    priority report_priority DEFAULT 'medium',
    
    -- Location data
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(11, 8) NOT NULL,
    location_name VARCHAR(255),
    address TEXT,
    geom GEOMETRY(POINT, 4326), -- PostGIS geometry for spatial queries
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    resolved_at TIMESTAMP WITH TIME ZONE,
    
    -- Additional metadata
    device_info JSONB, -- Device information when report was created
    weather_conditions JSONB, -- Weather data at time of report
    responder_id UUID REFERENCES users(id), -- Assigned responder
    response_notes TEXT,
    
    -- Indexes for better performance
    CONSTRAINT valid_coordinates CHECK (
        latitude >= -90 AND latitude <= 90 AND
        longitude >= -180 AND longitude <= 180
    )
);

-- Media files table for storing compressed media
CREATE TABLE IF NOT EXISTS report_media (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_id UUID REFERENCES emergency_reports(id) ON DELETE CASCADE,
    
    -- File information
    media_type media_type NOT NULL,
    original_filename VARCHAR(255),
    storage_path TEXT NOT NULL, -- Supabase storage path
    file_size INTEGER, -- File size in bytes
    
    -- Compression info
    original_size INTEGER, -- Original file size before compression
    compression_ratio DECIMAL(5, 2), -- Compression percentage
    quality_settings JSONB, -- Compression settings used
    
    -- Media metadata
    duration INTEGER, -- For audio/video in seconds
    dimensions JSONB, -- For images/videos {width: X, height: Y}
    format VARCHAR(10), -- File format (jpg, mp4, m4a, etc.)
    
    -- Processing status
    is_processed BOOLEAN DEFAULT FALSE,
    processing_error TEXT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Report updates/comments table for tracking progress
CREATE TABLE IF NOT EXISTS report_updates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_id UUID REFERENCES emergency_reports(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id),
    
    update_type VARCHAR(50) NOT NULL, -- 'comment', 'status_change', 'assignment', etc.
    message TEXT,
    old_value TEXT, -- For tracking changes
    new_value TEXT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Shelters table (for integration with existing shelter system)
CREATE TABLE IF NOT EXISTS emergency_shelters (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    address TEXT NOT NULL,
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(11, 8) NOT NULL,
    geom GEOMETRY(POINT, 4326),
    
    -- Capacity information
    max_capacity INTEGER NOT NULL DEFAULT 0,
    current_occupancy INTEGER DEFAULT 0,
    available_capacity INTEGER GENERATED ALWAYS AS (max_capacity - current_occupancy) STORED,
    
    -- Contact and facilities
    phone VARCHAR(20),
    contact_person VARCHAR(255),
    facilities JSONB, -- Array of available facilities
    accessibility_features JSONB,
    
    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    is_available BOOLEAN DEFAULT TRUE,
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Report assignments to shelters (when reports involve shelter allocation)
CREATE TABLE IF NOT EXISTS report_shelter_assignments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_id UUID REFERENCES emergency_reports(id) ON DELETE CASCADE,
    shelter_id UUID REFERENCES emergency_shelters(id),
    
    assigned_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    assigned_by UUID REFERENCES users(id),
    status VARCHAR(50) DEFAULT 'assigned', -- 'assigned', 'confirmed', 'cancelled'
    
    -- Person details for shelter assignment
    person_name VARCHAR(255),
    person_contact VARCHAR(20),
    number_of_people INTEGER DEFAULT 1,
    special_requirements TEXT
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_reports_user_id ON emergency_reports(user_id);
CREATE INDEX IF NOT EXISTS idx_reports_status ON emergency_reports(status);
CREATE INDEX IF NOT EXISTS idx_reports_priority ON emergency_reports(priority);
CREATE INDEX IF NOT EXISTS idx_reports_created_at ON emergency_reports(created_at);
CREATE INDEX IF NOT EXISTS idx_reports_location ON emergency_reports USING GIST(geom);

CREATE INDEX IF NOT EXISTS idx_media_report_id ON report_media(report_id);
CREATE INDEX IF NOT EXISTS idx_media_type ON report_media(media_type);

CREATE INDEX IF NOT EXISTS idx_updates_report_id ON report_updates(report_id);
CREATE INDEX IF NOT EXISTS idx_updates_created_at ON report_updates(created_at);

CREATE INDEX IF NOT EXISTS idx_shelters_location ON emergency_shelters USING GIST(geom);
CREATE INDEX IF NOT EXISTS idx_shelters_active ON emergency_shelters(is_active, is_available);

-- Create triggers for updating timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_reports_updated_at BEFORE UPDATE ON emergency_reports
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_media_updated_at BEFORE UPDATE ON report_media
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_shelters_updated_at BEFORE UPDATE ON emergency_shelters
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Function to automatically update geometry from lat/lng
CREATE OR REPLACE FUNCTION update_geom_from_lat_lng()
RETURNS TRIGGER AS $$
BEGIN
    NEW.geom = ST_SetSRID(ST_MakePoint(NEW.longitude, NEW.latitude), 4326);
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_reports_geom BEFORE INSERT OR UPDATE ON emergency_reports
    FOR EACH ROW EXECUTE FUNCTION update_geom_from_lat_lng();

CREATE TRIGGER update_shelters_geom BEFORE INSERT OR UPDATE ON emergency_shelters
    FOR EACH ROW EXECUTE FUNCTION update_geom_from_lat_lng();

-- Function to find nearby shelters for a report
CREATE OR REPLACE FUNCTION find_nearby_shelters(
    report_lat DECIMAL,
    report_lng DECIMAL,
    max_distance_km DECIMAL DEFAULT 50
)
RETURNS TABLE (
    shelter_id UUID,
    shelter_name VARCHAR,
    distance_km DECIMAL,
    available_capacity INTEGER,
    phone VARCHAR,
    facilities JSONB
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        s.id,
        s.name,
        ROUND(
            ST_Distance(
                ST_GeogFromText('POINT(' || report_lng || ' ' || report_lat || ')'),
                ST_GeogFromText('POINT(' || s.longitude || ' ' || s.latitude || ')')
            ) / 1000, 2
        ) as distance,
        s.available_capacity,
        s.phone,
        s.facilities
    FROM emergency_shelters s
    WHERE s.is_active = TRUE 
        AND s.is_available = TRUE
        AND ST_DWithin(
            ST_GeogFromText('POINT(' || report_lng || ' ' || report_lat || ')'),
            ST_GeogFromText('POINT(' || s.longitude || ' ' || s.latitude || ')'),
            max_distance_km * 1000
        )
    ORDER BY distance;
END;
$$ language 'plpgsql';

-- View for report statistics
CREATE OR REPLACE VIEW report_statistics AS
SELECT 
    DATE(created_at) as report_date,
    report_type,
    status,
    priority,
    COUNT(*) as count,
    AVG(CASE WHEN resolved_at IS NOT NULL 
        THEN EXTRACT(EPOCH FROM (resolved_at - created_at))/3600 
        ELSE NULL END) as avg_resolution_hours
FROM emergency_reports
GROUP BY DATE(created_at), report_type, status, priority
ORDER BY report_date DESC;

-- View for media storage statistics
CREATE OR REPLACE VIEW media_statistics AS
SELECT 
    media_type,
    COUNT(*) as total_files,
    SUM(file_size) as total_size_bytes,
    SUM(original_size) as total_original_size_bytes,
    ROUND(AVG(compression_ratio), 2) as avg_compression_ratio,
    SUM(CASE WHEN is_processed = TRUE THEN 1 ELSE 0 END) as processed_files
FROM report_media
GROUP BY media_type;

-- Row Level Security (RLS) policies
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE emergency_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE report_media ENABLE ROW LEVEL SECURITY;
ALTER TABLE report_updates ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only see their own data
CREATE POLICY "Users can view own profile" ON users
    FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can update own profile" ON users
    FOR UPDATE USING (auth.uid() = id);

-- Policy: Users can create their own reports
CREATE POLICY "Users can create own reports" ON emergency_reports
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can view own reports" ON emergency_reports
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can update own reports" ON emergency_reports
    FOR UPDATE USING (auth.uid() = user_id);

-- Policy: Users can manage media for their own reports
CREATE POLICY "Users can upload media for own reports" ON report_media
    FOR INSERT WITH CHECK (
        EXISTS (
            SELECT 1 FROM emergency_reports 
            WHERE id = report_id AND user_id = auth.uid()
        )
    );

CREATE POLICY "Users can view media for own reports" ON report_media
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM emergency_reports 
            WHERE id = report_id AND user_id = auth.uid()
        )
    );

-- Sample data for testing (uncomment to insert)
/*
INSERT INTO users (id, email, full_name, phone) VALUES 
('123e4567-e89b-12d3-a456-426614174000', 'john.doe@example.com', 'John Doe', '+1234567890'),
('123e4567-e89b-12d3-a456-426614174001', 'jane.smith@example.com', 'Jane Smith', '+1234567891');

INSERT INTO emergency_shelters (name, address, latitude, longitude, max_capacity, phone, facilities) VALUES
('Community Center Shelter', '123 Main St, Coastal City', 12.9716, 77.5946, 100, '+1234567890', 
 '["wifi", "medical_aid", "food_service", "pet_friendly"]'),
('School Emergency Shelter', '456 Oak Ave, Beach Town', 12.9800, 77.6000, 150, '+1234567891',
 '["wifi", "playground", "medical_aid", "food_service"]');
*/

-- Useful queries for the app:

-- 1. Get all reports with media count
/*
SELECT 
    r.*,
    COUNT(m.id) as media_count,
    ARRAY_AGG(DISTINCT m.media_type) as media_types
FROM emergency_reports r
LEFT JOIN report_media m ON r.id = m.report_id
GROUP BY r.id
ORDER BY r.created_at DESC;
*/

-- 2. Get reports near a location
/*
SELECT 
    *,
    ST_Distance(geom, ST_SetSRID(ST_MakePoint(77.5946, 12.9716), 4326)) * 111.32 as distance_km
FROM emergency_reports
WHERE ST_DWithin(geom, ST_SetSRID(ST_MakePoint(77.5946, 12.9716), 4326), 0.1)
ORDER BY distance_km;
*/

-- 3. Get compression statistics
/*
SELECT 
    media_type,
    COUNT(*) as files,
    ROUND(AVG(compression_ratio), 2) as avg_compression,
    pg_size_pretty(SUM(original_size)) as original_size,
    pg_size_pretty(SUM(file_size)) as compressed_size
FROM report_media 
WHERE is_processed = true
GROUP BY media_type;
*/