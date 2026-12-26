"""The database schema and the numbered steps that bring an older database up to it.

``PRAGMA user_version`` records the last step that ran. Opening a database runs every step with a higher number,
in order, and writes the number after each. A schema change is a new step at the end of ``MIGRATIONS``; a step that
has shipped is never edited.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable

_SCHEMA = """
CREATE TABLE IF NOT EXISTS captures (
    id INTEGER PRIMARY KEY,
    captured_at TEXT NOT NULL,
    received_at TEXT NOT NULL,
    kind TEXT NOT NULL,
    page_url TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ads (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    brand TEXT, model TEXT, year INTEGER, mileage_km INTEGER, fuel TEXT,
    engine_cc INTEGER, power_kw INTEGER, horse_power INTEGER, gearbox TEXT, chassis TEXT,
    doors TEXT, seats TEXT, city TEXT, is_dealer INTEGER, condition_new INTEGER,
    registration_in_price INTEGER, image_url TEXT, images_count INTEGER, currency TEXT,
    status TEXT, price INTEGER, base_price INTEGER, discount_pct REAL,
    first_price INTEGER, min_price INTEGER, max_price INTEGER,
    first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
    published_at TEXT, lifted_at TEXT, site_updated_at TEXT,
    has_details INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS observations (
    id INTEGER PRIMARY KEY,
    ad_id INTEGER NOT NULL REFERENCES ads(id),
    capture_id INTEGER NOT NULL REFERENCES captures(id),
    seen_at TEXT NOT NULL,
    source TEXT NOT NULL,
    search_key TEXT,
    price INTEGER, base_price INTEGER, discount_pct REAL, status TEXT
);
CREATE INDEX IF NOT EXISTS ix_observations_ad ON observations(ad_id, seen_at);
CREATE INDEX IF NOT EXISTS ix_observations_search ON observations(search_key);
CREATE TABLE IF NOT EXISTS ad_details (
    ad_id INTEGER PRIMARY KEY REFERENCES ads(id),
    captured_at TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS searches (
    key TEXT PRIMARY KEY,
    query TEXT NOT NULL,
    page_url TEXT NOT NULL,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    total_items INTEGER,
    times_seen INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    root_query TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    note TEXT,
    auto INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY,
    run_id INTEGER REFERENCES runs(id),
    kind TEXT NOT NULL,
    query TEXT,
    page INTEGER,
    ad_id INTEGER,
    day TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    attempts INTEGER NOT NULL DEFAULT 0,
    leased_at TEXT,
    created_at TEXT NOT NULL,
    done_at TEXT,
    total_items INTEGER,
    note TEXT
);
CREATE INDEX IF NOT EXISTS ix_tasks_pending ON tasks(status, kind, id);
CREATE INDEX IF NOT EXISTS ix_tasks_run ON tasks(run_id, kind, status);
CREATE INDEX IF NOT EXISTS ix_tasks_detail ON tasks(kind, ad_id);
CREATE TABLE IF NOT EXISTS crawl_state (
    key TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS valuations (
    ad_id INTEGER PRIMARY KEY REFERENCES ads(id),
    expected_price INTEGER NOT NULL,
    deal_pct REAL NOT NULL,
    computed_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_ads_last_seen ON ads(last_seen);
"""


def _baseline(conn: sqlite3.Connection) -> None:
    """Step 3: the whole schema, for a new database and for any made before the steps were numbered.

    Versions 1 to 3 were never recorded one by one, so this step asks the database what it lacks: missing tables
    are created (CREATE TABLE IF NOT EXISTS skips existing ones) and ``runs.auto`` is added where it is missing.
    """
    conn.executescript(_SCHEMA)
    if "auto" not in {row[1] for row in conn.execute("PRAGMA table_info(runs)")}:
        conn.execute("ALTER TABLE runs ADD COLUMN auto INTEGER NOT NULL DEFAULT 0")
        # Older databases do not say who started a run. A running full pass is treated as automatic: with the switch
        # off it waits, and "Pokreni ceo sajt" claims it as the user's.
        conn.execute("UPDATE runs SET auto = 1 WHERE kind = 'full' AND status = 'running'")


# (version the step leaves the database at, the step). Append only.
MIGRATIONS: tuple[tuple[int, Callable[[sqlite3.Connection], None]], ...] = ((3, _baseline),)

SCHEMA_VERSION = MIGRATIONS[-1][0]


def migrate(conn: sqlite3.Connection) -> int:
    """Run the steps the database has not had; returns how many ran."""
    current = int(conn.execute("PRAGMA user_version").fetchone()[0])
    ran = 0
    for version, step in MIGRATIONS:
        if version > current:
            step(conn)
            conn.execute(f"PRAGMA user_version={version}")
            ran += 1
    return ran
