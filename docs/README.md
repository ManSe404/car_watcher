---
project: "Car Watch"
prefix: CW
valid_as_of: 2026-12-26
owner: Stefan
---

# Documentation

Car Watch collects the car ads from polovniautomobili.com into a SQLite database on your own machine, through a
Chrome extension and a local Python service, and helps you judge prices. The project is **paused** since
2026-11-22 (see [roadmap](roadmap.md#paused)); open items are in the [roadmap](roadmap.md).

Read in this order:

| # | Document | What it answers | Status | Last checked |
|---|---|---|---|---|
| 0 | [index.html](index.html) | The project notebook: everything below on one generated page (`make docs`; never edited by hand) | current | 2026-12-26 |
| 1 | [product/vision.md](product/vision.md) | Why it exists, for whom, what you get, what it is not | current | 2026-11-16 |
| 2 | [product/features/README.md](product/features/README.md) | Every feature, its status and where it lives in the code | current | 2026-11-22 |
| 3 | [guides/setup.md](guides/setup.md) | How to install the host and the extension, run the UI, and what to redo after moving the repository | current | 2026-11-16 |
| 4 | [architecture/overview.md](architecture/overview.md) | How it is built: parts, flows, failures, privacy, security | current | 2026-11-16 |
| 5 | [diagrams/context.md](diagrams/context.md) | Car Watch and the systems around it | current | 2026-11-16 |
| 6 | [diagrams/container.md](diagrams/container.md) | The parts of the extension and the service | current | 2026-11-16 |
| 7 | [diagrams/flow-page-capture.md](diagrams/flow-page-capture.md) | What happens to a page you open | current | 2026-12-26 |
| 8 | [diagrams/flow-collection.md](diagrams/flow-collection.md) | How planned collection runs in the worker tab | current | 2026-11-16 |
| 9 | [reference/services/extension.md](reference/services/extension.md) | The extension: parts, build, fixed values, storage, contracts | current | 2026-11-16 |
| 10 | [reference/services/service.md](reference/services/service.md) | The Python service: its three programs, setup, settings, files, contracts | current | 2026-11-16 |
| 11 | [reference/codebase.md](reference/codebase.md) | Where each part lives in the code | current | 2026-11-22 |
| 12 | [reference/data-model.md](reference/data-model.md) | The SQLite tables and what writes them | current | 2026-11-16 |
| 13 | [reference/api.md](reference/api.md) | Native messages, extension messages, UI routes | current | 2026-11-16 |
| 14 | [reference/configuration.md](reference/configuration.md) | Every `CARWATCH_*` setting | current | 2026-11-16 |
| 15 | [reference/cli.md](reference/cli.md) | The `carwatch` and `carwatch-host` commands | current | 2026-11-16 |
| 16 | [guides/development.md](guides/development.md) | Checks, the dev loop, the contract tests, conventions | current | 2026-11-22 |
| 17 | [roadmap.md](roadmap.md) | Open work in priority order: collection fixes first, then trends and the dashboard | current | 2026-11-22 |
| 18 | [../AGENTS.md](../AGENTS.md) | The rules every change must keep and the commands | current | 2026-12-26 |
| 19 | [architecture/components/](architecture/components/host.md) | One file per component (user, site, extension, host, revalue, ui, db): the facts the notebook draws | current | 2026-12-26 |
| 20 | [architecture/runtime.md](architecture/runtime.md), [personal-data.md](architecture/personal-data.md), [risks.md](architecture/risks.md) | The two flows; no personal data is kept; the risks | current | 2026-12-26 |
| 21 | [architecture/data.md](architecture/data.md), [deployment.md](architecture/deployment.md), [crosscutting.md](architecture/crosscutting.md) | Pointers into the overview; nothing is deployed | current | 2026-12-26 |
| 22 | [product/glossary.md](product/glossary.md), [product/users-and-problems.md](product/users-and-problems.md) | The terms; a pointer to the vision | current | 2026-12-26 |
| 23 | [guides/testing.md](guides/testing.md), [guides/release.md](guides/release.md), [design/README.md](design/README.md), [operations/README.md](operations/README.md) | How the tests run; release, design and operations do not apply | current | 2026-12-26 |

**Layout.** `product/` says why and what, `architecture/` how it is built, `diagrams/` holds the Mermaid
diagrams, `reference/` what exists and can be checked against the code (one page per deployable under
`reference/services/`), `guides/` how to do things, `roadmap.md` what comes next. `adr/` holds no decision
records: the rules every change must keep are in `AGENTS.md`. A change updates the documents it makes wrong in the
same commit.
