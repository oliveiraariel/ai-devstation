-- Private executor ledger. A report records past evidence only.
CREATE TABLE ExecutionLog (
    execution TEXT PRIMARY KEY CHECK(length(execution) BETWEEN 1 AND 96),
    revision TEXT NOT NULL,
    started INTEGER NOT NULL CHECK(started > 0),
    finished INTEGER,
    status TEXT NOT NULL CHECK(status IN ('open','closed','uncertain')),
    CHECK((finished IS NULL) = (status = 'open'))
) STRICT;
CREATE UNIQUE INDEX single_pending ON ExecutionLog((1)) WHERE status != 'closed';
CREATE TABLE ExecutionEvent (
    execution TEXT NOT NULL REFERENCES ExecutionLog(execution),
    name TEXT NOT NULL,
    payload TEXT NOT NULL,
    digest TEXT NOT NULL CHECK(length(digest) = 64),
    PRIMARY KEY(execution,name)
) STRICT;
