-- v21.1: store descriptive ACS context separately from scored indicator observations.
CREATE TABLE IF NOT EXISTS context_observations (
 id BIGSERIAL PRIMARY KEY,
 geography_id VARCHAR(12) NOT NULL,
 indicator TEXT NOT NULL,
 value DOUBLE PRECISION NOT NULL,
 unit TEXT NOT NULL,
 source TEXT NOT NULL,
 source_status TEXT NOT NULL DEFAULT 'live',
 reference_period TEXT NOT NULL,
 retrieved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
 CONSTRAINT uq_context_geo_indicator_period_source UNIQUE(geography_id,indicator,reference_period,source)
);
CREATE INDEX IF NOT EXISTS context_observations_geo_idx ON context_observations(geography_id);
