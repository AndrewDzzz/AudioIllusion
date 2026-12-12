# Software Environment

## Runtime Requirements

- **Python:** 3.10 or newer
- **Core dependencies:**
  - `numpy >= 1.23`
  - `scipy >= 1.9`
- **Build backend:** `setuptools >= 68`
- **External services / network:** None. All rendering, sampling, decoy generation, challenge construction, and validation run strictly offline on local WAV and JSON files.

## Development Dependencies

Listed in `requirements-dev.txt`:

- `pytest >= 8.0`
- `ruff >= 0.6`

## Installation & Isolation Checks

Install in editable mode for local development:

```bash
python3 -m pip install -e .
```

Build an offline wheel and verify packaged configuration loading outside the repository checkout:

```bash
python3 -m pip wheel --no-deps --no-build-isolation --wheel-dir /tmp/wheels .
python3 -m pytest tests/test_installed_package.py -q
```
