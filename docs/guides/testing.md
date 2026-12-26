# Testing

`make test` at the root runs pytest in `service/` and vitest in `extension/`, both offline; `make check` adds
ruff, the type checks, the extension build and `docs-check`. What the tests cover and how the contract between
the two sides is pinned by shared fixtures: [development.md](development.md#what-the-tests-cover).
