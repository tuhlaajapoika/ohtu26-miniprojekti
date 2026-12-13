# Development notes

Notes about documentation links, linting, formatting etc.

## Docs

- [BibtexParser](https://bibtexparser.readthedocs.io/en/main/quickstart.html)
- [Pylint](https://pylint.readthedocs.io/en/stable/)
- [Python: argparse](https://docs.python.org/3/library/argparse.html)
- [Ruff](https://docs.astral.sh/ruff/)

## Testing

### Coverage

Run tests and create branch coverage report:

```shell
coverage run --branch -m pytest; coverage html; coverage report -m
```

or with `pytest-cov`:

```shell
# uses coverage.py
pytest --cov=src --cov-branch --cov-report=html --cov-report=term src
# for both html and xml reports, use: --cov-report=html --cov-report=xml
```

Coverage in VS Code

Install required vscode [Python](https://marketplace.visualstudio.com/items?itemName=ms-python.python) extension if not installed. "Testing" icon should be visible in the sidepanel, right click and enable if not. Select "Run Tests with Coverage" and UI should show tests' status and coverage, both in the panel and in opened files.

### Robot Framework

Sections assumes everything is run in a virtual environment (or with `uv run` prefix).

Run robot tests [robotcode](#robotcode) or alternatively with:

```shell
# -P, --pythonpath    equivalent to robotcode configuration, searches resources
robot -P src/tests/robot/resources/:src/tests/robot/keywords src/tests/robot
```

List issues:

```shell
robocop check
```

#### robotcode

```shell
# Run all tests (paths in pyproject.toml)
robotcode run

# Perform static analysis on the Robot Framework project
robotcode analyze code
# Unused definitions (already configured in pyproject.toml)
robotcode analyze code --collect-unused

# Run tests tagged with "export", see export/__init__.robot
robotcode run -i export
# or single file
robotcode run src/tests/robot/export/export.robot
```

#### robotcode – configuration

Show current profile:

```shell
robotcode profiles show
```

List config files read used by `robotcode`:

```shell
robotcode config files
```

#### robotcode – results

```shell
# Headline status of the latest run
robotcode results summary

# Headline status + the list of failing tests with their messages
robotcode results summary --failed

# Just the failing tests, sorted by who took longest
robotcode results show --failed --sort elapsed

# Full execution trace of every test that touches "Login"
robotcode results log --search Login

# Statistics grouped by tag (most failing tag first)
robotcode results stats --by tag

# What's broken now that wasn't broken before?
robotcode results diff baseline/output.xml
```

### Ruff

[Comparing Ruff and Pylint](https://pydevtools.com/handbook/explanation/how-do-ruff-and-pylint-compare/)

Ruff sorts imports through its linter, not formatter (`ruff format`).

To check and fix everything, including imports sort, run:

```shell
uv run ruff check --fix .
# or when venv is active
ruff check --fix
```

To only sort imports and exclude other fixes, run:

```shell
uv run ruff check --select I --fix .
# or when venv is active
ruff check --select I --fix
```

```shell
ruff check --fix .   # auto-fix common issues
ruff format .        # format code
pylint src/          # semantic analysis in CI
```
