# Agent instructions

Car Watch collects the car ads of polovniautomobili.com into a local SQLite database: a Chrome extension in
`extension/` and a Python service in `service/` that Chrome starts through native messaging. The project is
paused (see the [roadmap](docs/roadmap.md#paused)). How it is built is in the [documentation](docs/README.md); the
checks and conventions are in the [development guide](docs/guides/development.md).

## Commands

From the root (`Makefile`, `make help` lists the targets): `make install`, `make lint`, `make typecheck`,
`make test`, `make build`, `make types`, and `make check` for all of them plus `docs-check`. Each of the first four has a
`-service` and an `-extension` half. `make docs` rebuilds the notebook `docs/index.html` after a change under
`docs/`; the page is never edited by hand.

## Rules

- Collection runs only in the user's own Chrome session: from the pages the user opens and from the pinned worker
  tab, which fetches the site's own Next.js page data same-origin, one request at a time with a gap of seconds.
- Nothing tries to get around the site's bot protection. A refusal (403, 429, 503 or a challenge page) pauses all
  collection for `blocked_pause_hours`; there is no fallback that requests the site another way.
- Only the allow-list of car fields in `extension/lib/extract.ts` leaves the browser. Phone numbers and e-mail
  addresses are removed from descriptions, and seller data never reaches the database.
- When the site's page data changes shape, the extension reports drift and stores nothing; the fix starts in
  `extension/lib/extract.ts`.
- The data is for personal use: never publish or share ad content.
- Chrome starts `carwatch-host` for each native message and reads its one reply. Nothing has to run beforehand:
  no long-running service, no port, no token in the extension build, no systemd unit.
- The host answers fast: scikit-learn is loaded only by the valuation, which runs as a detached
  `carwatch revalue` under a lock file.
- A host reply stays under Chrome's 1 MB limit; the host turns an oversized reply into an error.
- Host errors worth retrying (a locked database) answer `"retry": true`, so the capture stays in the extension's
  outbox.
- The public key in `extension/wxt.config.ts` pins the extension id; `service/src/carwatch/install.py` must match
  it.
- SQL is written only in `store.py`, `work_store.py` and `schema.py` of `service/src/carwatch/`; a schema change is
  a new numbered step at the end of `MIGRATIONS` in `schema.py`, never an edit of a shipped one.
- The host's reply shapes are defined in `models.py`; `extension/lib/generated/replies.ts` is generated from them
  (`make types` after changing a reply model) and never edited.
- A rule that must hold from now on goes into this file; the repository keeps no decision records.
