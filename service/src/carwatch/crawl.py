"""Collection planning for the extension's worker tab.

The service decides what to fetch; the extension only executes requests in the user's own browser and
reports back. Two kinds of work exist:

* search pages: a full pass over every passenger-car ad on the site, split into price bands because the
  site stops paging deep result lists. A band with more ads than ``partition_cap`` is halved.
* ad pages: details (damage, registration, origin, equipment) for ads that have none yet, up to a daily limit,
  best deals first.

When the site refuses requests, everything pauses for ``blocked_pause_hours``; nothing tries to get around it.
"""

from __future__ import annotations

import json
import math
import sqlite3
from datetime import datetime, timedelta
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

from carwatch import work_store
from carwatch.config import Settings
from carwatch.models import Capture, RunProgress, TaskFailure, WorkBatch, WorkStatus, WorkTask
from carwatch.store import Store, iso

PAGE_SIZE = 25
SEARCH_PATH = "/auto-oglasi/pretraga"
FULL_ROOT: dict[str, str] = {"showOldNew": "all"}

# Starting price bands (EUR) for a full pass; dense bands get halved further when they exceed the cap.
FULL_BANDS: list[tuple[int, int | None]] = [
    (0, 999), (1000, 1999), (2000, 2999), (3000, 3999), (4000, 4999), (5000, 5999), (6000, 7499),
    (7500, 8999), (9000, 10999), (11000, 13499), (13500, 16499), (16500, 19999), (20000, 24999),
    (25000, 31999), (32000, 44999), (45000, 69999), (70000, None),
]  # fmt: skip

# Ads not seen for this long are not worth fetching details for.
DETAIL_FRESHNESS = timedelta(days=10)
# How long details wait for the fair-price model after a full pass.
VALUATION_WAIT = timedelta(minutes=15)


def band_query(base: dict[str, str], low: int, high: int | None) -> dict[str, str]:
    query = {k: v for k, v in base.items() if k not in {"priceFrom", "priceTo", "page"}}
    query["priceFrom"] = str(low)
    if high is not None:
        query["priceTo"] = str(high)
    return query


def split_band(query: dict[str, str]) -> list[dict[str, str]] | None:
    """Halve a price band; None when it cannot be split any further."""
    low = int(query.get("priceFrom", "0") or 0)
    high_raw = query.get("priceTo")
    if high_raw is None or high_raw == "":
        edge = max(low * 2, low + 1000)
        return [band_query(query, low, edge - 1), band_query(query, edge, None)]
    high = int(high_raw)
    if high <= low:
        return None
    mid = (low + high) // 2
    return [band_query(query, low, mid), band_query(query, mid + 1, high)]


class Crawler:
    def __init__(self, store: Store, settings: Settings) -> None:
        self.store = store
        self.settings = settings
        self.tz = ZoneInfo(settings.timezone)

    # ---- runs -------------------------------------------------------------------------------------

    def start_full_run(self, now: datetime) -> int:
        """Start a pass over the whole site, or return the one already running.

        Either way the pass now counts as started by the user, so it runs even with automatic collection off.
        """
        with self.store.connect() as conn:
            running = self._running_run(conn, "full")
            if running is not None:
                work_store.claim_run_for_user(conn, running)
                return running
            return self._create_run(
                conn, "full", FULL_ROOT, now, [band_query(FULL_ROOT, lo, hi) for lo, hi in FULL_BANDS]
            )

    def start_search_run(self, query: dict[str, str], now: datetime) -> int:
        """Collect every page of one search (e.g. the one open in the browser)."""
        root = {k: v for k, v in query.items() if k != "page" and v not in ("", None)}
        with self.store.connect() as conn:
            return self._create_run(conn, "search", root, now, [root])

    def _create_run(
        self, conn: sqlite3.Connection, kind: str, root: dict[str, str], now: datetime,
        partitions: list[dict[str, str]], auto: bool = False,
    ) -> int:  # fmt: skip
        run_id = work_store.insert_run(conn, kind, json.dumps(root, ensure_ascii=False), iso(now), int(auto))
        for query in partitions:
            self._add_search_task(conn, run_id, query, 1, now)
        return run_id

    def _add_search_task(
        self, conn: sqlite3.Connection, run_id: int, query: dict[str, str], page: int, now: datetime
    ) -> None:
        work_store.insert_search_task(
            conn, run_id, json.dumps(query, ensure_ascii=False, sort_keys=True), page, iso(now)
        )

    def _running_run(self, conn: sqlite3.Connection, kind: str) -> int | None:
        return work_store.running_run_id(conn, kind)

    def _last_full_start(self, conn: sqlite3.Connection) -> datetime | None:
        started = work_store.last_full_start(conn)
        return datetime.fromisoformat(started) if started else None

    def _maybe_start_full_run(self, conn: sqlite3.Connection, now: datetime) -> None:
        if self._running_run(conn, "full") is not None:
            return
        last = self._last_full_start(conn)
        if last is None or now - last >= timedelta(days=self.settings.crawl_interval_days):
            bands = [band_query(FULL_ROOT, lo, hi) for lo, hi in FULL_BANDS]
            self._create_run(conn, "full", FULL_ROOT, now, bands, auto=True)

    # ---- details ----------------------------------------------------------------------------------

    def _today(self, now: datetime) -> str:
        return now.astimezone(self.tz).date().isoformat()

    def _details_planned_today(self, conn: sqlite3.Connection, now: datetime) -> int:
        return work_store.details_planned(conn, self._today(now))

    def _plan_details(self, conn: sqlite3.Connection, now: datetime) -> None:
        # Search pages first: details are chosen by deal score, which needs the finished pass.
        if work_store.search_in_progress(conn) or self._waiting_for_valuation(conn, now):
            return
        quota = self.settings.details_daily_limit - self._details_planned_today(conn, now)
        if quota <= 0:
            return
        ad_ids = work_store.ads_wanting_details(
            conn,
            iso(now - DETAIL_FRESHNESS),
            self.settings.details_price_max,
            self.settings.details_year_min,
            quota,
        )
        work_store.insert_detail_tasks(conn, ad_ids, self._today(now), iso(now))

    def _waiting_for_valuation(self, conn: sqlite3.Connection, now: datetime) -> bool:
        """Right after a full pass the fair prices are recomputed; wait a little so details go to the best deals."""
        last_finish = work_store.last_full_finish(conn)
        if not last_finish:
            return False
        finished = datetime.fromisoformat(last_finish)
        meta = work_store.valuation_state(conn)
        computed = json.loads(meta).get("computed_at") if meta else None
        fresh = computed is not None and datetime.fromisoformat(computed) >= finished
        return not fresh and now - finished < VALUATION_WAIT

    # ---- pause ------------------------------------------------------------------------------------

    def paused_until(self, conn: sqlite3.Connection) -> datetime | None:
        value = work_store.paused_until(conn)
        return datetime.fromisoformat(value) if value else None

    def pause(self, until: datetime | None) -> None:
        with self.store.connect() as conn:
            self._set_pause(conn, until)

    def _set_pause(self, conn: sqlite3.Connection, until: datetime | None) -> None:
        work_store.set_paused_until(conn, iso(until) if until else None)

    # ---- automatic collection switch --------------------------------------------------------------

    def auto_enabled(self, conn: sqlite3.Connection) -> bool:
        """Whether the service plans work on its own: the switch stored in the database, else the setting."""
        value = work_store.auto_switch(conn)
        if value is None:
            return self.settings.auto_full_runs
        return value == "1"

    def set_auto(self, enabled: bool) -> None:
        with self.store.connect() as conn:
            work_store.set_auto_switch(conn, "1" if enabled else "0")

    # ---- leasing ----------------------------------------------------------------------------------

    def _prepare(self, conn: sqlite3.Connection, now: datetime) -> datetime | None:
        """Reclaim expired leases and plan new work; returns the pause end if paused."""
        paused = self.paused_until(conn)
        if paused is not None and paused > now:
            return paused
        work_store.reclaim_expired_leases(conn, iso(now - timedelta(seconds=self.settings.lease_seconds)))
        if self.auto_enabled(conn):
            self._maybe_start_full_run(conn, now)
            self._plan_details(conn, now)
        return None

    def lease(self, now: datetime, limit: int = 10) -> WorkBatch:
        gap = self.settings.request_gap_seconds
        with self.store.connect() as conn:
            paused = self._prepare(conn, now)
            if paused is not None:
                return WorkBatch(gap_seconds=gap, paused_until=paused)
            rows = work_store.pending_tasks(conn, self.auto_enabled(conn), limit)
            work_store.lease_tasks(conn, [r["id"] for r in rows], iso(now))
        return WorkBatch(tasks=[self._to_work(r) for r in rows], gap_seconds=gap)

    @staticmethod
    def _to_work(row: sqlite3.Row) -> WorkTask:
        if row["kind"] == "search":
            params = dict(json.loads(row["query"]))
            params["page"] = str(row["page"])
            return WorkTask(id=row["id"], kind="search", path=SEARCH_PATH, params=params)
        path = urlparse(row["ad_url"]).path if row["ad_url"] else f"/auto-oglasi/{row['ad_id']}/oglas"
        return WorkTask(id=row["id"], kind="detail", path=path)

    # ---- results ----------------------------------------------------------------------------------

    def complete(self, task_id: int, capture: Capture, now: datetime) -> int | None:
        """Mark a task done and plan follow-up pages. Returns the run id if this finished a run."""
        with self.store.connect() as conn:
            task = work_store.task(conn, task_id)
            if task is None or task["status"] == "done":
                return None
            total = capture.search.total_items if capture.search else None
            note = None
            if (
                task["kind"] == "search"
                and capture.search is not None
                and capture.search.page not in (None, task["page"])
            ):
                note = f"sajt je vratio stranu {capture.search.page}"
            work_store.complete_task(conn, task_id, iso(now), total, note)
            if task["kind"] == "search" and task["page"] == 1:
                self._expand(conn, task, total or 0, now)
            return self._finish_if_done(conn, task["run_id"], now)

    def _expand(self, conn: sqlite3.Connection, task: sqlite3.Row, total: int, now: datetime) -> None:
        query = dict(json.loads(task["query"]))
        if total > self.settings.partition_cap:
            halves = split_band(query)
            if halves is not None:
                for half in halves:
                    self._add_search_task(conn, task["run_id"], half, 1, now)
                work_store.mark_task_split(conn, task["id"])
                return
        pages = min(math.ceil(total / PAGE_SIZE), math.ceil(self.settings.partition_cap / PAGE_SIZE))
        for page in range(2, pages + 1):
            self._add_search_task(conn, task["run_id"], query, page, now)

    def fail(self, task_id: int, failure: TaskFailure, now: datetime) -> int | None:
        with self.store.connect() as conn:
            task = work_store.task(conn, task_id)
            if task is None or task["status"] == "done":
                return None
            message = f"{failure.reason} {failure.status or ''} {failure.message or ''}".strip()[:300]
            if failure.reason == "blocked":
                self._set_pause(conn, now + timedelta(hours=self.settings.blocked_pause_hours))
                work_store.release_all_leases(conn)
                work_store.note_task(conn, task_id, message)
                return None
            if failure.reason == "retry":
                work_store.release_task(conn, task_id)
                return None
            if failure.reason == "gone":
                work_store.fail_task(conn, task_id, iso(now), message)
                if task["ad_id"] is not None:
                    work_store.mark_ad_removed(conn, task["ad_id"])
            else:
                attempts = task["attempts"] + 1
                status = "failed" if attempts >= 2 else "pending"
                work_store.record_attempt(conn, task_id, status, attempts, message)
            return self._finish_if_done(conn, task["run_id"], now)

    def _finish_if_done(self, conn: sqlite3.Connection, run_id: int | None, now: datetime) -> int | None:
        if run_id is None:
            return None
        if work_store.open_task_count(conn, run_id):
            return None
        if not work_store.finish_run(conn, run_id, iso(now)):
            return None
        cutoff = iso(now - timedelta(days=self.settings.capture_retention_days))
        work_store.clear_old_capture_payloads(conn, cutoff)
        return run_id

    # ---- status -----------------------------------------------------------------------------------

    def status(self, now: datetime) -> WorkStatus:
        with self.store.connect() as conn:
            paused = self._prepare(conn, now)
            auto = self.auto_enabled(conn)
            pending = work_store.open_work_count(conn, auto)
            run = self._progress(conn, self._latest_run_id(conn))
            last_full = self._last_full_start(conn)
            planned = self._details_planned_today(conn, now)
        next_full = last_full + timedelta(days=self.settings.crawl_interval_days) if last_full else None
        return WorkStatus(
            has_work=paused is None and pending > 0,
            auto=auto,
            paused_until=paused,
            run=run,
            next_full_run=next_full,
            details_today=planned,
            details_limit=self.settings.details_daily_limit,
        )

    def _latest_run_id(self, conn: sqlite3.Connection) -> int | None:
        return work_store.latest_run_id(conn)

    def _progress(self, conn: sqlite3.Connection, run_id: int | None) -> RunProgress | None:
        if run_id is None:
            return None
        run = work_store.run(conn, run_id)
        counts = work_store.task_counts(conn, run_id)
        ads_seen = work_store.ads_seen_since(conn, run["started_at"])
        return RunProgress(
            id=run["id"],
            kind=run["kind"],
            status=run["status"],
            started_at=datetime.fromisoformat(run["started_at"]),
            finished_at=datetime.fromisoformat(run["finished_at"]) if run["finished_at"] else None,
            tasks_total=counts["total"] or 0,
            tasks_done=counts["done"] or 0,
            tasks_failed=counts["failed"] or 0,
            ads_seen=ads_seen,
            note=run["note"],
            auto=bool(run["auto"]),
        )

    def runs(self, limit: int = 20) -> list[RunProgress]:
        with self.store.connect() as conn:
            ids = work_store.recent_run_ids(conn, limit)
            return [p for p in (self._progress(conn, i) for i in ids) if p is not None]

    def cancel_run(self, run_id: int, now: datetime) -> None:
        with self.store.connect() as conn:
            work_store.cancel_run(conn, run_id, iso(now))
            work_store.cancel_open_tasks(conn, run_id)
