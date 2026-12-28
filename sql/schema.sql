CREATE TABLE IF NOT EXISTS records (
    id          BIGSERIAL PRIMARY KEY,
    source      TEXT NOT NULL,
    event_id    TEXT,
    payload     JSONB NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    passed      BOOLEAN NOT NULL
);
CREATE INDEX IF NOT EXISTS records_source_time ON records (source, received_at DESC);

CREATE TABLE IF NOT EXISTS issues (
    id        BIGSERIAL PRIMARY KEY,
    record_id BIGINT NOT NULL REFERENCES records (id) ON DELETE CASCADE,
    kind      TEXT NOT NULL,
    field     TEXT NOT NULL,
    detail    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS issues_record ON issues (record_id);

-- Reporting views. Power BI and the dashboard read the same definitions.
CREATE OR REPLACE VIEW quality_by_source AS
SELECT source,
       count(*)                                        AS records,
       count(*) FILTER (WHERE passed)                  AS passed,
       round(100.0 * count(*) FILTER (WHERE passed) / count(*), 2) AS pass_rate,
       max(received_at)                                AS last_received
FROM records
GROUP BY source;

CREATE OR REPLACE VIEW quality_by_minute AS
SELECT source,
       date_trunc('minute', received_at)               AS minute,
       count(*)                                        AS records,
       round(100.0 * count(*) FILTER (WHERE passed) / count(*), 2) AS pass_rate
FROM records
GROUP BY source, date_trunc('minute', received_at);

CREATE OR REPLACE VIEW issue_summary AS
SELECT r.source, i.kind, i.field,
       count(*)              AS occurrences,
       min(r.received_at)    AS first_seen,
       max(r.received_at)    AS last_seen
FROM issues i
JOIN records r ON r.id = i.record_id
GROUP BY r.source, i.kind, i.field;
