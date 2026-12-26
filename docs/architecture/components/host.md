---
id: host
name: "Native host"
description: "carwatch-host: answers one native message per process, stores captures and plans collection"
kind: service
zone: "Local service"
status: unchecked
evidence: code
checked: 2026-12-26
links:
  - to: db
    what: "reads and writes ads, sightings, runs and tasks, SQL"
    status: unchecked
  - to: revalue
    what: "starts it detached when a run ends"
    status: unchecked
open:
  - "The valuation starts after any run, not only a full pass (roadmap 3)."
---

# Native host

## What it does

Validates each capture against the contract, stores it, hands out collection tasks and reports status. It is one of
the three programs of the service; the other two have their own files, the [valuation](revalue.md) and the
[UI](ui.md), and this file describes the package they share.

The Python package `carwatch` (Python 3.13 or newer, managed with uv). It stores what the extension collects,
plans further collection, computes the fair prices and serves the UI. Nothing in it runs all the time: it ships
three programs, each started when needed, over one SQLite file.

| Program | Started by | Lives | Entry point |
|---|---|---|---|
| `carwatch-host` | Chrome, for every native message from the extension | one message: reads it on stdin, answers on stdout, exits | `host.main` |
| `carwatch revalue` | the host when a collection run finishes, the UI's button, or you | until the fair-price model is fitted; one at a time under a lock file | `cli.main` → `jobs.revalue` |
| `carwatch ui` | you | until you stop it; listens on `CARWATCH_HOST:CARWATCH_PORT` (127.0.0.1:8050) | `cli.main` → `app.create_app` |

`carwatch install`, `uninstall` and `info` set up the host registration ([commands](../../reference/cli.md)).

The project is paused, so the status is `unchecked`: the code and its tests pass, and nothing is collected.

## Where it runs

Started by Chrome for each message; nothing runs beforehand.

## Code

`service/src/carwatch/host.py`, `crawl.py`, `work_store.py`, `store.py`, `schema.py`, `models.py`, `contract.py`.

## Install and run

```sh
cd service
uv sync
uv run carwatch install      # writes the host manifest for Chrome and Chromium (Linux)
uv run carwatch ui           # the UI, until you stop it
```

The host manifest points at `service/.venv/bin/carwatch-host`, so `carwatch install` has to run again after the
repository moves. A change in `src/carwatch/` reaches the host on its next message; restart `carwatch ui` to see
UI changes.

Checks: `uv run pytest`, `uv run ruff check src tests`, `uv run mypy --strict src`; from the root
`make check-service`.

## Configuration

`CARWATCH_*` environment variables, all optional, read by `Settings` in `src/carwatch/config.py`; the list is in
[configuration](../../reference/configuration.md). Chrome starts the host, so the host sees Chrome's environment, not your
shell's. The host passes its database path on to a valuation it starts. There is no `.env` file.

## What it writes

| What | Where | Written by |
|---|---|---|
| The database | `CARWATCH_DB_PATH` (default under `$XDG_DATA_HOME/carwatch/`) | the host, the UI and the valuation; the schema is created when a `Store` opens ([data model](../../reference/data-model.md)) |
| The valuation lock | next to the database, `.valuation.lock` appended to its name | `carwatch revalue`, the UI's valuation |
| The host manifests | `google-chrome/` and `chromium/` `NativeMessagingHosts/` under `$XDG_CONFIG_HOME` or `~/.config` | `carwatch install` |
| Desktop notifications | `notify-send`, when it exists and `CARWATCH_NOTIFY` is on | the host, on price drops |

Logs go to stderr: the host at warning level (Chrome passes them on to its own log), `carwatch ui` and
`carwatch revalue` at info level.

## Contracts

- **Native messages** from the extension: `HostRequest` in `src/carwatch/host.py`; unknown request fields are
  refused, unknown capture fields ignored. Every reply is `{"ok": true, "value": ...}` or
  `{"ok": false, "error": ..., "retry": bool}` and at most 1 MB ([interfaces](../../reference/api.md#native-messages-extension-to-host)).
- **The capture** and the work shapes: `src/carwatch/models.py`. The capture is pinned by the shared fixtures in
  `tests/fixtures/`; the reply shapes are written once: `src/carwatch/contract.py` turns the
  models into `extension/lib/generated/replies.ts` (`make types`), and `tests/test_contract.py` fails when the
  committed file differs.
- **The database:** `src/carwatch/schema.py`, schema version 3. `PRAGMA user_version` records the last numbered
  step that ran; opening a database runs the steps above it, and a schema change is a new step. The UI, the host and the valuation share the file (WAL mode, five-second busy timeout).
- **The UI routes:** [interfaces](../../reference/api.md#web-ui-routes). Server-rendered HTML; every POST checks the `Origin`
  header and every request the `Host` header against `CARWATCH_ALLOWED_HOSTS`.
- **The host manifest:** `manifest` in `src/carwatch/install.py`, name `io.github.manse404.carwatch`, allowing only
  the extension id pinned in `extension/wxt.config.ts`.

## Inside

| Module | Does |
|---|---|
| `host.py` | Framing, request validation, dispatch to the store and the planner |
| `crawl.py` | Runs, tasks, leases, price bands, detail planning, the pause and the automatic switch: the decisions and the transactions, no SQL |
| `work_store.py` | The SQL of those runs, tasks and planner state; every function takes the open connection |
| `store.py` | Connections, ingest of captures, the reads for the UI, the valuation's reads and writes |
| `schema.py` | The schema and its numbered upgrade steps |
| `contract.py` | The reply models as TypeScript for the extension |
| `analysis.py`, `jobs.py` | The snapshot, market statistics, comparison, deals, the fair-price model; the detached valuation and its lock |
| `app.py`, `web.py`, `charts.py`, `fmt.py`, `templates/` | The UI |
| `install.py`, `cli.py`, `config.py`, `notify.py`, `models.py` | Registration, the command line, settings, notifications, the shared shapes |

The full map is in [codebase](../../reference/codebase.md), the flows in [the architecture](../runtime.md).

## Tests

`tests/` runs offline with `uv run pytest`: the host as a function and as a real process with a framed message on
stdin, the store, the planner, the analysis, the install, the UI and the helpers. Every test database is created
under pytest's temporary folder.
