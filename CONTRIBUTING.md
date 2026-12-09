# Contributing

Use Python 3.11+, create a virtual environment and install `requirements-dev.txt`.
Run `ruff check .`, `pytest -q` and `python tests/validate_solution.py --out /tmp/validation.csv` before submitting a change.

For a model change, explain the business rule, add a small regression case and distinguish feasibility from optimality. Do not commit credentials, solver logs, Python caches or newly generated output directories. Keep the academic workbook and documented assumptions reproducible. Open an issue for a bug with the input assumptions, expected behavior and observed solver status.
