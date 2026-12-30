.PHONY: demo seed-demo test

demo:
	docker compose up -d --build --wait
	docker compose exec -T backend python backend/manage.py check_runtime_role
	$(MAKE) seed-demo

seed-demo:
	docker compose exec -T backend python backend/manage.py seed_demo

test:
	docker compose up -d --wait db redis
	uv run --frozen pytest

.PHONY: eval-demo
eval-demo:
	docker compose up -d --wait db redis
	WRITE_EVAL_REPORT=1 uv run --frozen pytest tests/test_eval_demo.py

.PHONY: test-worker-recovery
test-worker-recovery:
	sh scripts/test_worker_recovery.sh

.PHONY: profile-retrieval
profile-retrieval:
	docker compose up -d --wait db
	uv run --frozen pytest -s evals/profile_retrieval.py

.PHONY: test-workspace
test-workspace:
	sh scripts/test_workspace.sh

.PHONY: clean
clean:
	rm -rf .pytest_cache .ruff_cache .mypy_cache .coverage htmlcov coverage.xml
	rm -rf frontend/dist frontend/test-results frontend/playwright-report frontend/*.tsbuildinfo
	find ai_service backend evals packages scripts tests worker -type d -name __pycache__ -prune -exec rm -rf {} +
