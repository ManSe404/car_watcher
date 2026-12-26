// Generated from service/src/carwatch/models.py by `make types` (python -m carwatch.contract). Do not edit:
// change the model and regenerate. A service test fails when this file and the models differ.

export interface PriceChange {
  ad_id: number;
  title: string;
  old_price: number;
  new_price: number;
}

/**
 * What the badge on an ad page shows.
 */
export interface AdSummary {
  known: boolean;
  id: number;
  first_seen: string | null;
  last_seen: string | null;
  days_seen: number;
  first_price: number | null;
  price: number | null;
  min_price: number | null;
  max_price: number | null;
  price_changes: number;
  published_at: string | null;
  ui_url: string | null;
}

export interface IngestResult {
  ok: boolean;
  capture_id: number;
  ads_seen: number;
  new_ads: number;
  price_changes: PriceChange[];
  summary: AdSummary | null;
}

/**
 * One request for the extension's worker tab: a search results page or an ad page.
 */
export interface WorkTask {
  id: number;
  kind: 'search' | 'detail';
  path: string;
  params: Record<string, string>;
}

export interface WorkBatch {
  tasks: WorkTask[];
  gap_seconds: number;
  paused_until: string | null;
}

/**
 * What the worker reports when a request did not give usable data.
 *
 * blocked: the site refused (403/429/503 or a challenge page); all work pauses.
 * gone:    the ad no longer exists.
 * retry:   transient (the site deployed a new build); hand the task out again.
 * drift:   the JSON changed shape; error: anything else.
 */
export interface TaskFailure {
  reason: 'blocked' | 'gone' | 'retry' | 'drift' | 'error';
  status: number | null;
  message: string | null;
}

export interface RunProgress {
  id: number;
  kind: string;
  status: string;
  started_at: string;
  finished_at: string | null;
  tasks_total: number;
  tasks_done: number;
  tasks_failed: number;
  ads_seen: number;
  note: string | null;
  auto: boolean;
}

export interface WorkStatus {
  has_work: boolean;
  auto: boolean;
  paused_until: string | null;
  run: RunProgress | null;
  next_full_run: string | null;
  details_today: number;
  details_limit: number;
}
