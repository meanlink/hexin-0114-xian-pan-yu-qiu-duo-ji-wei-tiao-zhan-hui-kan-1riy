CREATE TABLE plays (
    play TEXT PRIMARY KEY,
    court TEXT NOT NULL REFERENCES courts(court),
    estimated INTEGER NOT NULL,
    margin INTEGER NOT NULL CHECK(margin>0),
    umpire TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'open' CHECK(state IN ('open','locked'))
);
