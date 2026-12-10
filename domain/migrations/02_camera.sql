CREATE TABLE replay_cameras (
    camera TEXT PRIMARY KEY,
    court TEXT NOT NULL REFERENCES courts(court),
    side TEXT NOT NULL CHECK(side IN ('line','wide')),
    baseline INTEGER NOT NULL,
    variance INTEGER NOT NULL CHECK(variance>=0),
    epoch INTEGER NOT NULL DEFAULT 1,
    enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1)),
    UNIQUE(court,side,camera)
);
