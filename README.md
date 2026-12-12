# IllusionAudio

Reference method code for **IllusionAudio: Accessible Audio CAPTCHAs via Human--AI Perceptual Asymmetry** (AAAI 2027, Artificial Intelligence for Social Impact Track).

IllusionAudio recasts the sine-wave speech illusion into an exact-subset audio selection challenge: users listen to a clean spoken reference and identify matching sine-wave speech variants among candidates that include a same-source non-illusion decoy and non-matching hard negatives.

## Release Scope

This repository provides a **method-code-only** implementation for defensive research and inspection:

- **Included:**
  - Installable `illusionaudio` Python package (`src/illusionaudio/`) with packaged canonical and randomized JSON configs.
  - Deterministic sine-wave speech renderer (`render_file`, `SinewaveConfig`) with backward-compatible `python3 main.py` CLI.
  - Deterministic randomized parameter sampling (`sample_sinewave_config`) with strict schema validation.
  - Deterministic same-source non-illusion decoy generator (`render_decoy_file`, `DecoyConfig`).
  - Deterministic local exact-subset challenge builder and validator (`build_challenge`, `validate_challenge`) for `3-choose-1`, `3-choose-2`, `4-choose-1`, and `4-choose-2` configurations (excluding `4-choose-3`).
  - Small bundled audio examples, an offline HTML demo (`example/captcha.html`), and automated unit, CLI, wheel-install, and repository-policy tests.
- **Not Included:**
  - RQ1--RQ4 evaluation outputs, fixed 320-challenge evaluation splits, or the 24,000-clip evaluation corpus.
  - Whisper fine-tuning code, learned attack code, or model checkpoints.
  - Commercial CAPTCHA collection, scraping, solver automation, API keys, endpoints, or credentials.
  - Human-study raw or participant-level records.

All security and usability claims in the paper are scoped strictly to the evaluated solvers, attack protocols, and prototype study conditions described in the paper.

## Installation

Requires Python 3.10+, NumPy, and SciPy (no network access or external APIs required):

```bash
python3 -m pip install -e .
```

For development and running tests/lint:

```bash
python3 -m pip install -r requirements-dev.txt
```

## Quickstart

### 1. Render a Sine-Wave Speech Variant

Canonical paper defaults (`configs/default.json`):

```bash
python3 scripts/render_illusion.py input_1.wav /tmp/illusion_default.wav
```

Deterministic randomized rendering (`configs/randomized.json`):

```bash
python3 scripts/render_illusion.py input_1.wav /tmp/illusion_rand.wav \
  --randomized --seed 20260725 --item-id input_1 --variant-index 1
```

Historical `main.py` compatibility interface (legacy `--overlap` maps to `frame_advance`):

```bash
python3 main.py input_1.wav /tmp/illusion_legacy.wav --decimate 6 --order 6 --overlap 0.30
```

### 2. Render a Same-Source Non-Illusion Decoy

```bash
python3 scripts/render_decoy.py input_1.wav /tmp/input_1_decoy.wav --seed 20260725
```

### 3. Build and Validate an Exact-Subset Challenge

From the bundled specification (`examples/challenge_spec.json`):

```bash
python3 scripts/build_challenge.py \
  --spec examples/challenge_spec.json \
  --base-dir . \
  --check-files \
  --output /tmp/challenge.json

python3 scripts/validate_challenge.py /tmp/challenge.json --base-dir . --check-files
```

Or construct a `4-choose-2` challenge explicitly with a generated decoy:

```bash
python3 scripts/build_challenge.py \
  --reference input_1.wav \
  --positive input_1-safe-sws.wav \
  --positive example/input_1_sws_1.wav \
  --decoy /tmp/input_1_decoy.wav \
  --negative example/input_3_sws.wav \
  --seed 20260725 \
  --challenge-id local-4-choose-2 \
  --check-files \
  --output /tmp/challenge_4c2.json

python3 scripts/validate_challenge.py /tmp/challenge_4c2.json --check-files
```

### 4. Installed Console Entry Points

After installing the package (`pip install .` or `pip install -e .`):

```bash
illusionaudio-render input_1.wav /tmp/illusion.wav
illusionaudio-decoy input_1.wav /tmp/decoy.wav --seed 20260725
illusionaudio-challenge build --spec examples/challenge_spec.json --base-dir . --check-files --output /tmp/challenge.json
illusionaudio-challenge validate /tmp/challenge.json --base-dir . --check-files
```

### 5. Offline Browser Prototype Demo

Open `example/captcha.html` locally in a browser (or serve the repository root via `python3 -m http.server`) to preview the reference-and-options interaction interface offline.

## Python API

```python
from illusionaudio import (
    SinewaveConfig,
    build_challenge,
    render_decoy_file,
    render_file,
    sample_sinewave_config,
    validate_challenge,
)

cfg = sample_sinewave_config(seed=20260725, item_id="input_1", variant_index=1)
render_file("input_1.wav", "/tmp/variant1.wav", cfg)
render_decoy_file("input_1.wav", "/tmp/decoy.wav", seed=20260725)

manifest = build_challenge(
    reference="input_1.wav",
    positives=["input_1-safe-sws.wav", "/tmp/variant1.wav"],
    negatives=["example/input_3_sws.wav"],
    decoy="/tmp/decoy.wav",
    seed=20260725,
    check_files=True,
)
assert validate_challenge(manifest, check_files=True) == []
```

## Verification

```bash
make test    # Run unit, CLI, wheel-install, and repository-policy tests
make lint    # Run Ruff static checks
make smoke   # Run end-to-end local rendering, decoy, and challenge workflow
make wheel   # Build an offline wheel distribution
```

## Repository Structure

```text
src/illusionaudio/       Core package (config, audio, LPC, renderer, sampling, decoy, challenges, packaged configs)
configs/                 Canonical default and randomized parameter distributions (JSON)
scripts/                 Local CLI scripts for illusion rendering, decoy generation, and challenge manifests
examples/                Sample challenge specification JSON
example/                 Offline browser demo and bundled sample WAV files
docs/                    Method overview, parameter tables, environment notes, and audio provenance
tests/                   Deterministic unit, CLI, wheel-install, and repository-policy tests
```

## Documentation

- [Method Overview](docs/METHOD.md)
- [Parameters and Distributions](docs/PARAMETERS.md)
- [Software Environment](docs/ENVIRONMENT.md)
- [Bundled Audio Provenance](docs/EXAMPLE_AUDIO.md)
- [Responsible Use](RESPONSIBLE_USE.md)
- [Security Policy](SECURITY.md)

## Citation

If you use this code or build upon IllusionAudio, please cite our paper (also available in [CITATION.cff](CITATION.cff)):

```bibtex
@inproceedings{ding2027illusionaudio,
  title     = {IllusionAudio: Accessible Audio CAPTCHAs via Human--AI Perceptual Asymmetry},
  author    = {Ding, Ziqi and Wan, Yunfeng and Song, Wei and Liu, Yi and Deng, Gelei and Sun, Nan and Pan, Shidong and Li, Yuekang},
  booktitle = {Proceedings of the AAAI Conference on Artificial Intelligence (AAAI), Artificial Intelligence for Social Impact Track},
  year      = {2027}
}
```

## License

Released under the [MIT License](LICENSE).
