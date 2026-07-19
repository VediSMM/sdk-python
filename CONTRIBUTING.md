# Contributing

Issues and focused pull requests are welcome. API behavior must remain aligned with the checked-in 83-operation contract and must not add administrative endpoints.

## Development

Use Python 3.9–3.13. Create an isolated environment and install development dependencies:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
```

Run the complete local gate before opening a pull request:

```bash
python scripts/sync_operations.py --check
python scripts/sync_service_stubs.py --check
python scripts/check_python39.py
python scripts/check_docs.py
python scripts/check_secrets.py
python -m ruff check .
python -m ruff format --check .
python -m mypy
python -m pytest -q
python -m build
python -m twine check dist/*
python scripts/inspect_artifacts.py
```

New behavior and bug fixes require a failing test first. Keep sync and async semantics aligned, preserve bounded resource use, and never add real credentials or production-mutating tests.

By contributing, you agree that your contribution is licensed under the MIT License.
