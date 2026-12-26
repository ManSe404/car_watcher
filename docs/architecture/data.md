# Data

One SQLite file (`CARWATCH_DB_PATH`) in WAL mode holds everything, at schema version 3; the tables and what
writes them are in [reference/data-model.md](../reference/data-model.md), the file itself in
[components/db.md](components/db.md). The extension keeps only its outbox, counters and the worker tab id in
extension storage.
