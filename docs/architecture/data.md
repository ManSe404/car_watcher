# Data

One SQLite file in WAL mode holds everything ([overview.md](overview.md#data)); the tables are in
[reference/data-model.md](../reference/data-model.md). The extension keeps only its outbox, counters and the
worker tab id in extension storage.
