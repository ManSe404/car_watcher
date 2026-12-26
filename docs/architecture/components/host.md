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
  - "The run and task SQL of `crawl.py` is not behind a store yet (roadmap 15)."
  - "The valuation starts after any run, not only a full pass (roadmap 3)."
---

# Native host

## What it does

Validates each capture against the contract, stores it, hands out collection tasks and reports status. Details: [reference/services/service.md](../../reference/services/service.md). The project is paused, so the status is `unchecked`: the code and its tests pass, and nothing is collected.

## Where it runs

Started by Chrome for each message; nothing runs beforehand.

## Code

`service/src/carwatch/host.py`, `crawl.py`, `store.py`, `models.py`.
