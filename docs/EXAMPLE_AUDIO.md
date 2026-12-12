# Bundled Audio Examples and Provenance

This repository includes five small synthetic/demo WAV clips (all under 160 KB, 24 kHz mono 16-bit PCM) strictly for local smoke testing, documentation examples, and the offline browser demo (`example/captcha.html`). None of these files are human-study recordings or part of the paper's fixed 320-challenge evaluation benchmark.

| File | Role | Format | Duration | Size |
| --- | --- | --- | --- | --- |
| `input_1.wav` | Clean speech example 1 | 24 kHz, mono, 16-bit PCM | 2.12 s | 101.8 KB |
| `input_1-safe-sws.wav` | Sine-wave speech rendering of `input_1.wav` | 24 kHz, mono, 16-bit PCM | 2.12 s | 101.8 KB |
| `example/input_1_sws_1.wav` | Alternate sine-wave rendering of `input_1.wav` | 24 kHz, mono, 16-bit PCM | 2.12 s | 101.8 KB |
| `example/input_3.wav` | Clean speech example 2 (used in `example/captcha.html`) | 24 kHz, mono, 16-bit PCM | 3.14 s | 150.8 KB |
| `example/input_3_sws.wav` | Sine-wave speech rendering of `example/input_3.wav` | 24 kHz, mono, 16-bit PCM | 3.14 s | 150.8 KB |

## Demo Files

- `example/captcha.html`: Self-contained offline HTML prototype demonstrating reference playback, option replay controls, and subset selection using the files inside `example/`.
- `examples/challenge_spec.json`: Local `3-choose-2` challenge specification referencing bundled WAV files so `scripts/build_challenge.py` and `scripts/validate_challenge.py` can be run without generating external data first.
