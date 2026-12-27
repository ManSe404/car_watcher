.DEFAULT_GOAL := help

# One command per verb for the whole repository: the Python service in service/ (uv) and the Chrome extension
# in extension/ (pnpm). CI calls these targets.

.PHONY: help install lint typecheck test check build dev types \
	install-service install-extension lint-service lint-extension typecheck-service typecheck-extension \
	test-service test-extension check-service check-extension

help: ## List all targets.
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z_-]+:.*?##/ { printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

install: install-service install-extension ## Install both parts, exactly as locked.
lint: lint-service lint-extension ## ruff (service) and Biome (extension).
typecheck: typecheck-service typecheck-extension ## mypy --strict (service) and tsc (extension).
test: test-service test-extension ## The offline tests of both parts.
check: lint typecheck test build docs-check ## Everything CI runs.

install-service: ## uv sync in service/, and a check that uv.lock matches pyproject.toml.
	cd service && uv lock --check && uv sync --frozen
lint-service: ## ruff check and format check.
	cd service && uv run --frozen ruff check src tests && uv run --frozen ruff format --check src tests
typecheck-service: ## mypy in strict mode.
	cd service && uv run --frozen mypy --strict src
test-service: ## pytest.
	cd service && uv run --frozen pytest
check-service: lint-service typecheck-service test-service ## The three service checks.

install-extension: ## pnpm install in extension/.
	cd extension && pnpm install --frozen-lockfile
lint-extension: ## Biome's recommended rules; a warning fails.
	cd extension && pnpm lint
typecheck-extension: ## tsc, no output.
	cd extension && pnpm compile
test-extension: ## vitest.
	cd extension && pnpm test
check-extension: lint-extension typecheck-extension test-extension build ## The extension checks.

types: ## Regenerate the extension's reply types from the service's models (after changing models.py).
	cd service && uv run --frozen python -m carwatch.contract > ../extension/lib/generated/replies.ts

build: ## Build the extension into extension/.output.
	cd extension && pnpm build

dev: ## WXT's development mode for the extension; load the unpacked output yourself.
	cd extension && pnpm dev

# --- Project notebook (docs_page.py from claude-role-skills) ---
# docs/index.html is drawn from the headers of the Markdown under docs/ by one generator at a pinned commit,
# fetched into the cache, never copied by hand and never edited. A newer generator is this one line. Both
# targets need the network once per revision.
DOCS_PAGE_REV ?= aee1dd8f999f14fbd4f8e1a9a325a294bccb8b72
DOCS_PAGE_URL := https://codeload.github.com/ManSe404/claude-role-skills/tar.gz/$(DOCS_PAGE_REV)
DOCS_PAGE := $(or $(XDG_CACHE_HOME),$(HOME)/.cache)/claude-role-skills/docs-page/$(DOCS_PAGE_REV)

.PHONY: docs docs-check
$(DOCS_PAGE)/shared/docs_page.py:
	@rm -rf $(DOCS_PAGE).part && mkdir -p $(DOCS_PAGE).part
	curl -fsSL --max-time 60 $(DOCS_PAGE_URL) | tar -xz -C $(DOCS_PAGE).part --strip-components=1 \
		--wildcards '*/shared' '*/plugins/software-engineering/.claude-plugin/plugin.json'
	@rm -rf $(DOCS_PAGE) && mv $(DOCS_PAGE).part $(DOCS_PAGE)

docs: $(DOCS_PAGE)/shared/docs_page.py ## Rebuild docs/index.html, the project notebook.
	python3 $(DOCS_PAGE)/shared/docs_page.py .

docs-check: $(DOCS_PAGE)/shared/docs_page.py ## Fail on a notebook error, or when docs/ changed after docs/index.html was built.
	python3 $(DOCS_PAGE)/shared/docs_page.py check .
	python3 $(DOCS_PAGE)/shared/docs_page.py . --check
