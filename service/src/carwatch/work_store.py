"""The SQL of collection planning: runs, tasks, the planner's state, and the rows of ads and captures it touches.

Every function takes the open connection, so the caller (`crawl.py`) keeps deciding where a transaction starts
and ends: one planning step reads and writes several of these tables and commits once. Nothing here opens a
connection, commits or decides anything; times arrive and leave as the ISO text the database stores.
"""

from __future__ import annotations

import sqlite3

# With automatic collection off, only work the user started is handed out: their searches and the full passes they
# started themselves. Detail pages and the automatic pass wait. Expects the task table aliased as ``t``.
_USER_STARTED = "(t.kind = 'search' AND NOT EXISTS (SELECT 1 FROM runs r WHERE r.id = t.run_id AND r.auto = 1))"

# ---- runs -----------------------------------------------------------------------------------------


def insert_run(conn: sqlite3.Connection, kind: str, root_query: str, started_at: str, auto: int) -> int:
    cur = conn.execute(
        "INSERT INTO runs (kind, root_query, started_at, status, auto) VALUES (?, ?, ?, 'running', ?)",
        (kind, root_query, started_at, auto),
    )
    return int(cur.lastrowid or 0)


def claim_run_for_user(conn: sqlite3.Connection, run_id: int) -> None:
    conn.execute("UPDATE runs SET auto = 0 WHERE id = ?", (run_id,))


def running_run_id(conn: sqlite3.Connection, kind: str) -> int | None:
    row = conn.execute(
        "SELECT id FROM runs WHERE kind = ? AND status = 'running' ORDER BY id DESC LIMIT 1", (kind,)
    ).fetchone()
    return int(row["id"]) if row else None


def last_full_start(conn: sqlite3.Connection) -> str | None:
    row = conn.execute("SELECT MAX(started_at) AS s FROM runs WHERE kind = 'full'").fetchone()
    return str(row["s"]) if row and row["s"] else None


def last_full_finish(conn: sqlite3.Connection) -> str | None:
    row = conn.execute("SELECT MAX(finished_at) FROM runs WHERE kind = 'full' AND status = 'done'").fetchone()
    return str(row[0]) if row and row[0] else None


def finish_run(conn: sqlite3.Connection, run_id: int, finished_at: str) -> bool:
    """Close a running run; False when it was not running any more."""
    updated = conn.execute(
        "UPDATE runs SET status = 'done', finished_at = ? WHERE id = ? AND status = 'running'",
        (finished_at, run_id),
    ).rowcount
    return bool(updated)


def cancel_run(conn: sqlite3.Connection, run_id: int, finished_at: str) -> None:
    conn.execute(
        "UPDATE runs SET status = 'cancelled', finished_at = ? WHERE id = ? AND status = 'running'",
        (finished_at, run_id),
    )


def latest_run_id(conn: sqlite3.Connection) -> int | None:
    row = conn.execute(
        "SELECT id FROM runs ORDER BY CASE status WHEN 'running' THEN 0 ELSE 1 END, id DESC LIMIT 1"
    ).fetchone()
    return int(row["id"]) if row else None


def run(conn: sqlite3.Connection, run_id: int) -> sqlite3.Row:
    row: sqlite3.Row = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
    return row


def recent_run_ids(conn: sqlite3.Connection, limit: int) -> list[int]:
    return [r["id"] for r in conn.execute("SELECT id FROM runs ORDER BY id DESC LIMIT ?", (limit,))]


# ---- tasks ----------------------------------------------------------------------------------------


def insert_search_task(conn: sqlite3.Connection, run_id: int, query: str, page: int, created_at: str) -> None:
    conn.execute(
        "INSERT INTO tasks (run_id, kind, query, page, created_at) VALUES (?, 'search', ?, ?, ?)",
        (run_id, query, page, created_at),
    )


def insert_detail_tasks(conn: sqlite3.Connection, ad_ids: list[int], day: str, created_at: str) -> None:
    conn.executemany(
        "INSERT INTO tasks (kind, ad_id, day, created_at) VALUES ('detail', ?, ?, ?)",
        [(ad_id, day, created_at) for ad_id in ad_ids],
    )


def details_planned(conn: sqlite3.Connection, day: str) -> int:
    row = conn.execute("SELECT COUNT(*) FROM tasks WHERE kind = 'detail' AND day = ?", (day,)).fetchone()
    return int(row[0])


def search_in_progress(conn: sqlite3.Connection) -> bool:
    row = conn.execute(
        "SELECT 1 FROM tasks WHERE kind = 'search' AND status IN ('pending', 'leased') LIMIT 1"
    ).fetchone()
    return bool(row)


def ads_wanting_details(
    conn: sqlite3.Connection, seen_since: str, price_max: int | None, year_min: int | None, limit: int
) -> list[int]:
    """Active ads without details and without a detail task, best deals first."""
    rows = conn.execute(
        """
        SELECT a.id FROM ads a
        LEFT JOIN valuations v ON v.ad_id = a.id
        WHERE a.has_details = 0
          AND a.price IS NOT NULL
          AND a.last_seen >= ?
          AND COALESCE(a.status, 'active') = 'active'
          AND (? IS NULL OR a.price <= ?)
          AND (? IS NULL OR a.year >= ?)
          AND NOT EXISTS (SELECT 1 FROM tasks t WHERE t.kind = 'detail' AND t.ad_id = a.id
                          AND t.status IN ('pending', 'leased', 'failed'))
        ORDER BY v.deal_pct IS NULL, v.deal_pct DESC, a.first_seen DESC
        LIMIT ?
        """,
        (seen_since, price_max, price_max, year_min, year_min, limit),
    ).fetchall()
    return [r["id"] for r in rows]


def reclaim_expired_leases(conn: sqlite3.Connection, leased_before: str) -> None:
    conn.execute(
        "UPDATE tasks SET status = 'pending', leased_at = NULL WHERE status = 'leased' AND leased_at < ?",
        (leased_before,),
    )


def pending_tasks(conn: sqlite3.Connection, auto: bool, limit: int) -> list[sqlite3.Row]:
    """The next tasks to hand out, search pages first, each with its ad's address."""
    return conn.execute(
        """SELECT t.*, a.url AS ad_url FROM tasks t LEFT JOIN ads a ON a.id = t.ad_id
           WHERE t.status = 'pending' AND (? OR """
        + _USER_STARTED
        + """)
           ORDER BY CASE t.kind WHEN 'search' THEN 0 ELSE 1 END, t.id LIMIT ?""",
        (auto, limit),
    ).fetchall()


def lease_tasks(conn: sqlite3.Connection, task_ids: list[int], leased_at: str) -> None:
    conn.executemany(
        "UPDATE tasks SET status = 'leased', leased_at = ? WHERE id = ?",
        [(leased_at, task_id) for task_id in task_ids],
    )


def task(conn: sqlite3.Connection, task_id: int) -> sqlite3.Row | None:
    row: sqlite3.Row | None = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    return row


def complete_task(
    conn: sqlite3.Connection, task_id: int, done_at: str, total_items: int | None, note: str | None
) -> None:
    conn.execute(
        "UPDATE tasks SET status = 'done', done_at = ?, total_items = ?, note = ? WHERE id = ?",
        (done_at, total_items, note, task_id),
    )


def mark_task_split(conn: sqlite3.Connection, task_id: int) -> None:
    conn.execute("UPDATE tasks SET note = 'podeljeno' WHERE id = ?", (task_id,))


def note_task(conn: sqlite3.Connection, task_id: int, note: str) -> None:
    conn.execute("UPDATE tasks SET note = ? WHERE id = ?", (note, task_id))


def release_all_leases(conn: sqlite3.Connection) -> None:
    conn.execute("UPDATE tasks SET status = 'pending', leased_at = NULL WHERE status = 'leased'")


def release_task(conn: sqlite3.Connection, task_id: int) -> None:
    conn.execute("UPDATE tasks SET status = 'pending', leased_at = NULL WHERE id = ?", (task_id,))


def fail_task(conn: sqlite3.Connection, task_id: int, done_at: str, note: str) -> None:
    conn.execute(
        "UPDATE tasks SET status = 'failed', done_at = ?, note = ? WHERE id = ?",
        (done_at, note, task_id),
    )


def record_attempt(conn: sqlite3.Connection, task_id: int, status: str, attempts: int, note: str) -> None:
    conn.execute(
        "UPDATE tasks SET status = ?, attempts = ?, leased_at = NULL, note = ? WHERE id = ?",
        (status, attempts, note, task_id),
    )


def open_task_count(conn: sqlite3.Connection, run_id: int) -> int:
    row = conn.execute(
        "SELECT COUNT(*) FROM tasks WHERE run_id = ? AND status IN ('pending', 'leased')", (run_id,)
    ).fetchone()
    return int(row[0])


def open_work_count(conn: sqlite3.Connection, auto: bool) -> int:
    """Tasks waiting or handed out that may run now: all of them, or only the user's with the switch off."""
    row = conn.execute(
        "SELECT COUNT(*) FROM tasks t WHERE t.status IN ('pending', 'leased') AND (? OR " + _USER_STARTED + ")",
        (auto,),
    ).fetchone()
    return int(row[0])


def task_counts(conn: sqlite3.Connection, run_id: int) -> sqlite3.Row:
    row: sqlite3.Row = conn.execute(
        """SELECT COUNT(*) AS total,
                  SUM(status = 'done') AS done,
                  SUM(status = 'failed') AS failed
           FROM tasks WHERE run_id = ?""",
        (run_id,),
    ).fetchone()
    return row


def cancel_open_tasks(conn: sqlite3.Connection, run_id: int) -> None:
    conn.execute(
        "UPDATE tasks SET status = 'failed', note = 'otkazano' WHERE run_id = ? AND status IN ('pending', 'leased')",
        (run_id,),
    )


# ---- the planner's state --------------------------------------------------------------------------


def valuation_state(conn: sqlite3.Connection) -> str | None:
    row = conn.execute("SELECT value FROM crawl_state WHERE key = 'valuation'").fetchone()
    return str(row["value"]) if row and row["value"] else None


def paused_until(conn: sqlite3.Connection) -> str | None:
    row = conn.execute("SELECT value FROM crawl_state WHERE key = 'paused_until'").fetchone()
    return str(row["value"]) if row and row["value"] else None


def set_paused_until(conn: sqlite3.Connection, value: str | None) -> None:
    conn.execute(
        "INSERT INTO crawl_state (key, value) VALUES ('paused_until', ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (value,),
    )


def auto_switch(conn: sqlite3.Connection) -> str | None:
    """The stored switch for automatic collection; None when it was never set."""
    row = conn.execute("SELECT value FROM crawl_state WHERE key = 'auto'").fetchone()
    return None if row is None or row["value"] is None else str(row["value"])


def set_auto_switch(conn: sqlite3.Connection, value: str) -> None:
    conn.execute(
        "INSERT INTO crawl_state (key, value) VALUES ('auto', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (value,),
    )


# ---- ads and captures, inside the same transactions -----------------------------------------------


def mark_ad_removed(conn: sqlite3.Connection, ad_id: int) -> None:
    conn.execute("UPDATE ads SET status = 'removed' WHERE id = ?", (ad_id,))


def ads_seen_since(conn: sqlite3.Connection, since: str) -> int:
    row = conn.execute("SELECT COUNT(*) FROM ads WHERE last_seen >= ?", (since,)).fetchone()
    return int(row[0])


def clear_old_capture_payloads(conn: sqlite3.Connection, cutoff: str) -> None:
    conn.execute("UPDATE captures SET payload = '{}' WHERE received_at < ? AND payload != '{}'", (cutoff,))
