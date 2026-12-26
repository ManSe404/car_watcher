---
id: ui
name: "Web UI"
description: "carwatch ui: the Serbian pages over the database"
kind: service
zone: "Local service"
status: unchecked
evidence: code
checked: 2026-12-26
links:
  - to: db
    what: "reads ads, market statistics and runs, SQL"
    status: unchecked
  - to: revalue
    what: "runs the same valuation on demand"
    status: unchecked
open:
  - "Opening `/runs` plans work on a GET (roadmap 11)."
---

# Web UI

## What it does

Ads, one ad with its price chart, market, deals, compare, searches and runs. Routes: [reference/api.md](../../reference/api.md#web-ui-routes). The project is paused, so the status is `unchecked`: the code and its tests pass, and nothing is collected. How it is installed, configured and tested: [the service](host.md#install-and-run). How it defends itself: [crosscutting](../crosscutting.md#security-of-the-ui).

## Where it runs

FastAPI and Jinja on 127.0.0.1 while the user runs it.

## Code

`service/src/carwatch/app.py`, `web.py`, `charts.py`, `templates/`.
