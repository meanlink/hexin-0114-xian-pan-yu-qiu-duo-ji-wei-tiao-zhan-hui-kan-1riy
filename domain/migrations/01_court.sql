CREATE TABLE IF NOT EXISTS demo_manifest (
    fixture TEXT PRIMARY KEY,
    installed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE courts (
    court TEXT PRIMARY KEY,
    league TEXT NOT NULL,
    max_gap INTEGER NOT NULL CHECK(max_gap>0),
    frame_ms INTEGER NOT NULL CHECK(frame_ms>0),
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'open' CHECK(state IN ('open','paused'))
);
