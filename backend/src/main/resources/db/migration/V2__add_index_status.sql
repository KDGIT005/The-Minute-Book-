-- V2: Add search indexing status and timestamp to meetings table
ALTER TABLE meetings ADD COLUMN index_status VARCHAR(16) DEFAULT 'NOT_INDEXED';
ALTER TABLE meetings ADD COLUMN indexed_at TIMESTAMP NULL;
