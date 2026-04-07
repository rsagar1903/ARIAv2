-- Initialize RIG Troubleshooting System Database
-- This file is automatically executed when PostgreSQL container starts

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For text search

-- Create initial system settings
-- (These will be inserted after tables are created by Alembic)

-- Note: Actual tables are created via Alembic migrations
-- This file is for extensions and initial setup only