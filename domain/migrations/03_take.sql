CREATE TABLE takes (
    take TEXT PRIMARY KEY,
    camera TEXT NOT NULL REFERENCES replay_cameras(camera),
    at_ms INTEGER NOT NULL CHECK(at_ms>=0),
    length_ms INTEGER NOT NULL CHECK(length_ms>0),
    reported_shift INTEGER NOT NULL,
    quality INTEGER NOT NULL CHECK(quality BETWEEN 1 AND 100),
    synced_epoch INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'ready' CHECK(state IN ('ready','discarded')),
    revision INTEGER NOT NULL DEFAULT 1,
    UNIQUE(camera,at_ms)
);
