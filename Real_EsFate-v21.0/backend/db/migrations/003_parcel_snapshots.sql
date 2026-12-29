CREATE TABLE IF NOT EXISTS parcel_snapshots (
    id VARCHAR(64) PRIMARY KEY,
    parcel_id VARCHAR(20) NOT NULL,
    source VARCHAR(160) NOT NULL,
    source_status VARCHAR(30) NOT NULL DEFAULT 'live',
    retrieved_at TIMESTAMP WITH TIME ZONE NOT NULL,
    payload JSON NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_parcel_snapshots_parcel_id ON parcel_snapshots(parcel_id);
CREATE INDEX IF NOT EXISTS ix_parcel_snapshots_retrieved_at ON parcel_snapshots(retrieved_at);
