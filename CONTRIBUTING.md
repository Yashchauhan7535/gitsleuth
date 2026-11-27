# Contributing to gitsleuth

Thank you for your interest in contributing to **gitsleuth**.

## Core Principles

- **Zero runtime dependencies**: Keep runtime code strictly within the Python 3.10+ standard library.
- **Cross-platform parity**: Every path, encoding, and subprocess call must work cleanly on Linux, macOS, and Windows.
- **Strict typing and clean boundaries**: All public and internal functions use full type annotations, frozen dataclasses for results, and small single-purpose functions.

## Local Setup

```bash
git clone https://github.com/<your-username>/gitsleuth.git
cd gitsleuth
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

## Running Checks

```bash
ruff check .
mypy src tests
pytest -v
```

## Pull Request Checklist

- Add focused tests with temporary git repositories for any behavioral change.
- Ensure `ruff check .`, `mypy src tests`, and `pytest` pass cleanly.
- Use Conventional Commit messages (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `ci:`).
