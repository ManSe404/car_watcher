# Development

## Checks

```sh
make install     # uv sync in service/, pnpm install in extension/, both exactly as locked
make check       # lint, typecheck, test, build and docs-check: everything CI runs
make types       # regenerate extension/lib/generated/replies.ts after changing the reply models
make docs        # rebuild docs/index.html after a change under docs/
```

The root `Makefile` has one target per verb (`install`, `lint`, `typecheck`, `test`, `build`, `dev`, `check`,
`types`, `docs`, `docs-check`), each of the first four with a `-service` and an `-extension` half; `make help` lists them.
`lint` is ruff over the service and Biome over the extension (`extension/biome.json`: the recommended rules, a
warning fails, the generated `lib/generated/` is left out, the formatter and import sorting are off). Biome parses
TypeScript itself, so it does not depend on the installed compiler version. By hand:
`cd service && uv run pytest && uv run ruff check src tests && uv run mypy --strict src` and
`cd extension && pnpm lint && pnpm test && pnpm compile && pnpm build`.

`pnpm compile` is `tsc --noEmit`; `pnpm test` is `vitest run`. CI (`.github/workflows/checks.yml`) calls the same
make targets on every pull request, one job per side (`service`, `extension`), with `uv lock --check` and
`ruff format --check` inside them, and a `docs` job that runs `make docs-check`; `service` and `extension` are
required checks on `master`. Run `make check` before you push.

## The loop

- **Service.** The host is a new process for every message, so a change in `service/src/carwatch/` takes effect
  on the next message; no restart. Restart `carwatch ui` to see UI changes.
- **Extension.** `pnpm build`, then reload the extension in `chrome://extensions`. `pnpm dev` runs WXT's
  development mode; `wxt.config.ts` turns off WXT's own browser launch (`webExt.disabled`), so load the unpacked
  output yourself.
- **Moving the repository** changes the path of `carwatch-host` and of the unpacked extension: run
  `uv run carwatch install` again and load the extension again from the new folder
  ([setup](setup.md#after-moving-the-repository)).

## What the tests cover

- The host's tests also start it as a real program with a framed message on stdin, the way Chrome does.
- A test checks that the extension id in `install.py` matches the public key in `extension/wxt.config.ts`.
- A test answers a message in a fresh process and checks that scikit-learn was not loaded: only the valuation
  may load it.
- Every test database is created under pytest's temporary folder (`service/tests/conftest.py`).

## The contract between extension and service

The extension's tests turn the made-up, site-shaped pages in `extension/tests/fixtures/` into the contract files
in `service/tests/fixtures/` (as Vitest file snapshots), and the Python tests read those same files. A change on
either side of the contract fails a test. The site-shaped pages deliberately contain a seller name, phone and
address, so the tests also prove those are dropped. When the contract changes on purpose, update the snapshots
with `pnpm exec vitest run -u` in `extension/`, then change `service/src/carwatch/models.py` to match.

The host's replies are defined once, in `service/src/carwatch/models.py`. `make types` writes them as TypeScript
into `extension/lib/generated/replies.ts` (`carwatch.contract`), `extension/lib/messages.ts` re-exports them, and
`service/tests/test_contract.py` fails when the committed file differs from the models; a renamed field then
fails `pnpm compile` wherever the extension uses it. The requests (`HostRequest`) and the outer status reply are
still written on both sides by hand.

If the site changes its data, the popup shows "Sajt je promenio format" and nothing is stored. The fix starts in
`extension/lib/extract.ts`; the service side changes only if the contract does.

## Conventions

- SQL lives in `store.py` (ads, captures, valuations), `work_store.py` (runs, tasks, planner state) and
  `schema.py` (the schema and its steps). `crawl.py` opens each planning transaction and passes the open
  connection to `work_store`. No module imports another module's `_private` names.
- A schema change is a new numbered step at the end of `MIGRATIONS` in `schema.py`; a shipped step is never
  edited.
- Python: ruff with line length 120 and rules E, F, I, B, UP, SIM, RUF; mypy strict.
- No seller data, phone numbers or e-mail addresses in fixtures except the made-up ones the tests check are
  dropped.
- Messages shown to the user are in Serbian; code, comments and documents are in English.

## Documents

A change updates the documents it makes wrong in the same commit: [the architecture](../architecture/overview.md),
[the diagrams](../diagrams/), and the pages under [reference](../reference/) (the schema, settings, messages,
routes and commands are all listed there).
