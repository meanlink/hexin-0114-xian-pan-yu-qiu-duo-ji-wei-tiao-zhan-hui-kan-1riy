CREATE TABLE camera_tolerance_rollup (
    camera TEXT PRIMARY KEY REFERENCES replay_cameras(camera),
    court TEXT NOT NULL REFERENCES courts(court),
    tolerance_ms INTEGER NOT NULL CHECK(tolerance_ms >= 0),
    over_tolerance_takes INTEGER NOT NULL DEFAULT 0 CHECK(over_tolerance_takes >= 0),
    worst_abs_shift INTEGER NOT NULL DEFAULT 0 CHECK(worst_abs_shift >= 0)
);

CREATE TABLE resync_trials (
    trial_key TEXT PRIMARY KEY,
    camera TEXT NOT NULL REFERENCES replay_cameras(camera),
    court TEXT NOT NULL REFERENCES courts(court),
    role TEXT NOT NULL,
    active_baseline INTEGER NOT NULL,
    trial_baseline INTEGER NOT NULL,
    tolerance_ms INTEGER NOT NULL CHECK(tolerance_ms >= 0),
    over_tolerance_takes INTEGER NOT NULL CHECK(over_tolerance_takes >= 0),
    recovered_takes INTEGER NOT NULL CHECK(recovered_takes >= 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
