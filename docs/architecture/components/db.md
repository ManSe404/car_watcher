---
id: db
name: "SQLite database"
description: "One local file with captures, ads, sightings, details, valuations, runs and tasks"
kind: store
zone: "Local service"
status: unchecked
evidence: code
checked: 2026-12-26
open:
  - "No numbered migrations yet (roadmap 6)."
---

# SQLite database

## What it does

The only state. Tables and what writes them: [reference/data-model.md](../../reference/data-model.md).

## Where it runs

One file at `CARWATCH_DB_PATH`, WAL mode.

## Code

Schema in `service/src/carwatch/store.py`.
