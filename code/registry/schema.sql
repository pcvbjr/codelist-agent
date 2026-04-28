CREATE TABLE IF NOT EXISTS codelists (
    id TEXT PRIMARY KEY,
    concept_label TEXT NOT NULL,
    medical_intent TEXT NOT NULL,
    patterns_json TEXT NOT NULL,
    parent_id TEXT REFERENCES codelists(id),
    created_by_persona TEXT NOT NULL,
    created_in_session TEXT NOT NULL,
    autoresearch_run_id TEXT,
    test_f1 REAL,
    test_precision REAL,
    test_recall REAL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
