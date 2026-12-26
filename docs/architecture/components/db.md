---
id: db
name: "SQLite database"
description: "One local file with captures, ads, sightings, details, valuations, runs and tasks"
kind: store
zone: "Local service"
status: unchecked
evidence: code
checked: 2026-12-26
---

# SQLite database

## What it does

The only state. Tables and what writes them: [reference/data-model.md](../../reference/data-model.md).

## Where it runs

One file at `CARWATCH_DB_PATH`, WAL mode, schema version 3 (`PRAGMA user_version`).

## Code

Schema and its numbered upgrade steps in `service/src/carwatch/schema.py`; the SQL is only in `store.py`
(ads, captures, valuations) and `work_store.py` (runs, tasks, planner state).
