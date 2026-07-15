check:
	cd apps/api && ruff check . && mypy app
	python scripts/check_python_format.py
	cd apps/web && npm run lint && npm run build && npm test
