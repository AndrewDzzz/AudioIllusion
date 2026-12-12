PYTHON ?= python3
RUFF ?= ruff

.PHONY: test lint wheel smoke clean check

test:
	$(PYTHON) -m pytest -q

lint:
	$(RUFF) check src tests scripts main.py

wheel:
	$(PYTHON) -m pip wheel --no-deps --no-build-isolation --wheel-dir dist .

smoke:
	$(PYTHON) -c 'import tempfile, subprocess, sys; from pathlib import Path; \
	d = Path(tempfile.mkdtemp(prefix="illusionaudio-smoke-")); \
	subprocess.run([sys.executable, "scripts/render_illusion.py", "input_1.wav", str(d / "illusion.wav"), "--randomized", "--seed", "20260725"], check=True); \
	subprocess.run([sys.executable, "scripts/render_decoy.py", "input_1.wav", str(d / "decoy.wav"), "--seed", "20260725"], check=True); \
	subprocess.run([sys.executable, "scripts/build_challenge.py", "--reference", "input_1.wav", "--positive", "input_1-safe-sws.wav", "--positive", str(d / "illusion.wav"), "--decoy", str(d / "decoy.wav"), "--negative", "example/input_3_sws.wav", "--seed", "20260725", "--check-files", "--output", str(d / "challenge.json")], check=True); \
	subprocess.run([sys.executable, "scripts/validate_challenge.py", str(d / "challenge.json"), "--check-files"], check=True); \
	print("Smoke check passed in", d)'

clean:
	rm -rf build dist .pytest_cache .ruff_cache src/*.egg-info

check: test lint smoke
