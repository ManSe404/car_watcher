---
id: revalue
name: "Valuation"
description: "carwatch revalue: fits the fair-price model over the snapshot and writes a valuation per ad"
kind: service
zone: "Local service"
status: unchecked
evidence: code
checked: 2026-12-26
links:
  - to: db
    what: "reads the snapshot and replaces the valuations, SQL"
    status: unchecked
---

# Valuation

## What it does

A detached process under a lock file, the only one that loads scikit-learn. The project is paused, so the status is `unchecked`: the code and its tests pass, and nothing is collected. What it computes: [runtime](../runtime.md#fair-prices). How the package is installed and tested: [the service](host.md#install-and-run).

## Where it runs

On the user's machine, started by the host or from the UI.

## Code

`service/src/carwatch/jobs.py`, `analysis.py`.
