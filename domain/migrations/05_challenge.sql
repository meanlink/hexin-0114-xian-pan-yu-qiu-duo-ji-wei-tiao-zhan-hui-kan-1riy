CREATE TABLE challenges (
    challenge TEXT PRIMARY KEY,
    play TEXT NOT NULL REFERENCES plays(play),
    reason TEXT NOT NULL,
    category TEXT NOT NULL CHECK(category IN ('singles','doubles')),
    pinned_take TEXT REFERENCES takes(take),
    pinned_epoch INTEGER,
    court_revision INTEGER,
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','released','manual_review')),
    UNIQUE(play,reason)
);
