.PHONY: validate roadmap roadmap-status issues test quality methods bundle verify-bundle bootstrap-dry-run

validate:
	uv run riopa validate --root .
	uv run riopa roadmap validate --root .

roadmap:
	uv run riopa roadmap validate --root .

roadmap-status:
	uv run riopa roadmap status --root . --output ROADMAP_STATUS.md

issues:
	uv run riopa roadmap generate-issues --root .

# Check a local proposal against the same reviewed standard as other adopters.
.PHONY: maintenance-check
maintenance-check: export UV_OFFLINE := 1
maintenance-check: export UV_LOCKED := 1
maintenance-check: export CARGO_NET_OFFLINE := true
maintenance-check:
	@git symbolic-ref --short HEAD | grep -vx main
	@test "$$(git -C "$${REPOSITORY_STANDARDS:?Set REPOSITORY_STANDARDS to the pinned checkout}" rev-parse HEAD)" = 06cbb4d763719f0ef00ea22b519c9f496482b8de
	git -C "$$REPOSITORY_STANDARDS" diff --quiet HEAD -- scripts/local_agent_maintenance.py
	git diff --check HEAD
	uv run python -I -B "$$REPOSITORY_STANDARDS/scripts/local_agent_maintenance.py" check-diff --repo-dir .
	uv run python scripts/check_workflow_policy.py --root .
	$(MAKE) validate test

# Unit and integration tests.
test:
	uv run pytest

quality:
	uv run ruff check .
	uv run ruff format --check .
	uv run riopa validate --root .
	uv run riopa roadmap validate --root .
	uv run pytest --cov=riopa_provenance --cov-branch --cov-report=term-missing --cov-fail-under=90

methods:
	uv run riopa methods --manifest examples/minimal/snapshot-manifest.json --output examples/minimal/METHODS.md

bundle:
	uv run riopa research-object --manifest examples/minimal/snapshot-manifest.json --output-dir dist/example-research-object

verify-bundle: bundle
	cd dist/example-research-object && sha256sum --check checksums.sha256

bootstrap-dry-run:
	bash scripts/bootstrap_github.sh \
		--owner edithatogo \
		--repo riopa-infrastructure \
		--visibility public \
		--create-project \
		--create-issues \
		--cross-repo \
		--mirror-umbrella

.PHONY: codex-next codex-status codex-bootstrap-dry-run

codex-next:
	uv run python scripts/codex_orchestrator.py next --write

codex-status:
	uv run python scripts/codex_orchestrator.py status

codex-bootstrap-dry-run:
	bash scripts/bootstrap_codex_handoff.sh --skip-quality
