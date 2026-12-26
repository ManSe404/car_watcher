---
flows:
  - name: "Page capture"
    steps:
      - text: "The user opens a search or an ad page on the site"
        components: [user, site, extension]
        status: ok
      - text: "The extension picks the allowed car fields and sends the capture to the host"
        components: [extension, host]
        status: ok
      - text: "The host validates and stores the capture and answers with what it knows about the ad"
        components: [host, db]
        status: ok
  - name: "Collection"
    steps:
      - text: "The background worker asks the host for work on its alarm"
        components: [extension, host, db]
        status: ok
      - text: "The pinned worker tab fetches one page of the site's own data and sends the capture"
        components: [extension, site, host]
        status: risk
      - text: "The host marks the task done, plans more pages, and finishes the run when no task is open"
        components: [host, db]
        status: ok
      - text: "When a run ends the host starts the valuation, which replaces the fair prices"
        components: [host, revalue, db]
        status: risk
---

# Runtime

The two flows of the header are drawn by hand in [flow-page-capture.md](../diagrams/flow-page-capture.md) and
[flow-collection.md](../diagrams/flow-collection.md). The two steps marked risk are the open roadmap items 1 and
3: a capture the host rejects is not reported, and the valuation starts after any run.

## Pages you open

Every search and ad page you open is saved. On a full page load the content script reads `__NEXT_DATA__`; when
you click inside the site, the page hook passes on the JSON the site's own code fetched. The capture goes to the
background, which sends it to the host as a native message. The host stores it and answers with what it knows
about the ad, which the badge shows. See [page-capture](../diagrams/flow-page-capture.md).

## Planned collection

The host decides what to fetch; the extension only executes it. See
[collection-flow](../diagrams/flow-collection.md).

1. Every 10 minutes (first one minute after the extension starts, and on browser start) the background asks the
   host for its status. If there is work and no worker tab is open, it opens a pinned, inactive tab on the site's
   search page with `#carwatch-worker`.
2. The worker tab reads the site's current build id, then asks for tasks in batches of 10 and fetches each one's
   data URL with the user's own session, waiting `request_gap_seconds` plus up to one second of random jitter
   between requests.
3. Each answer goes back as a capture with its `task_id`. When the first page of a search band is in, the host
   adds the remaining pages (25 ads a page) or halves the band if it holds more than `partition_cap` ads. The
   worker does not read the host's answer to a capture: a capture the host rejects leaves its task leased until
   `lease_seconds` pass, and then the task is handed out again ([roadmap](../roadmap.md) item 1).
4. When no task is left, the tab reports `work-done` and the background closes it.

What the host plans by itself, each time it prepares work (on every `status` and `work-next` message, and when
the UI's `/runs` page is opened):

- **A full pass** over the whole site when the last one started `crawl_interval_days` ago or more. How many search
  pages a pass takes depends on how many ads the site has, at 25 a page.
- **Detail pages** (damage, registration, origin, equipment) for active ads seen in the last 10 days that have
  none yet, up to `details_daily_limit` a day, best deals first. They wait until no search page is pending, and
  for up to 15 minutes after a full pass so the fair prices are fresh.
- **Leases.** A task handed out and not reported within `lease_seconds` is handed out again.

## Failures

| Reported as | When | What the host does |
|---|---|---|
| `blocked` | 403, 429, 503, or HTML instead of JSON (a challenge page) | Pauses all collection for `blocked_pause_hours` and returns every leased task to pending. The worker tab stops. Nothing tries to get around it. |
| `retry` | 404 with HTML: the site deployed a new build | Hands the task out again; the tab reloads to learn the new build id, at most three times in ten minutes. |
| `gone` | A detail page answers `notFound`, redirects, comes back as a search, or is neither a search nor an ad | Marks the task failed and the ad `removed`. The last case can also be a change in the site's data ([roadmap](../roadmap.md) item 2). |
| `drift` | The JSON changed shape | Counts an attempt; nothing is stored. On a page you opened, the popup shows "Sajt je promenio format". |
| `error` | Anything else | Counts an attempt; a task fails for good after two. |

## The automatic switch and the pause

- The popup's switch is stored in the database (`crawl_state.auto`); until it is first used, `auto_full_runs`
  decides. Off, the host starts no full pass and plans no detail pages, and an automatic pass under way waits.
  Searches you start, and full passes you start with "Pokreni ceo sajt", still run; starting a full pass while an
  automatic one waits claims it as yours.
- "Pauziraj 24 h" stores `crawl_state.paused_until`; while it lasts, nothing is handed out, your own searches
  included. "Nastavi" clears it.

## Fair prices

`carwatch revalue` fits gradient boosting on log price over the latest snapshot (ads seen since the start of the
last finished full pass, or the last 14 days before the first one) with five-fold out-of-fold predictions, so
every ad's expected price comes from a model that never saw that ad. It needs at least 150 ads. It replaces the
`valuations` table. The host starts it as a detached process whenever a collection run finishes, a full pass or
a search you started; the UI runs it inside its own process from the button on `/runs`; and you can run it by
hand. A lock file next to the database keeps it to one at a time.

## The UI

`carwatch ui` serves server-rendered pages over the same database until you stop it. The extension does not use
it. The pages are listed in [the vision](../product/vision.md#what-you-get) and the routes in
[api.md](../reference/api.md).
