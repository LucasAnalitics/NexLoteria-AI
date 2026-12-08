-- Proposed schema; apply through a reviewed database migration.
CREATE TABLE IF NOT EXISTS lottery_research_report (
    modality varchar(32) NOT NULL,
    protocol varchar(128) NOT NULL,
    digest varchar(64) NOT NULL CHECK (digest ~ '^[0-9a-f]{64}$'),
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (modality, protocol, digest)
);
