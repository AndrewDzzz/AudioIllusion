# IllusionAudio Method Overview

This document maps the modules in `src/illusionaudio/` to the three stages of **IllusionAudio** presented in the paper.

## 1. Sine-Wave Speech Rendering (`renderer.py`, `audio.py`, `lpc.py`, `sampling.py`)

Given a clean mono speech waveform $x \in \mathbb{R}^L$, IllusionAudio renders sine-wave speech variants:

$$\tilde{x}^{(j)} = \mathcal{S}_{\text{sine}}(x; \psi_j), \qquad \psi_j \sim \Psi$$

Conceptual pipeline implemented in `render_file`:

```text
Input: clean mono WAV x at sample rate fs, configuration psi
1. Apply pre-emphasis filtfilt([1], [1, 0.75]) and 4th-order zero-phase Butterworth band-pass [low_hz, high_hz].
2. Decimate by integer factor d and peak-normalize to 0.5.
3. Slide rectangular frames of length frame_length with hop max(1, int(frame_length * frame_advance)):
   a. Compute Levinson-Durbin LPC coefficients of order 2*p + 2 (skip silent or singular frames).
   b. Convert LPC polynomial to line spectral pairs (LSP) and extract formant frequencies and bandwidths.
   c. Synthesize sine components for frequencies > 90 Hz weighted by exp(bandwidth / bandwidth_scale).
   d. Multiply by a Hann window and frame RMS, then overlap-add into the buffer.
4. Polyphase-upsample by d, match original sample length L, peak-normalize to 0.5, and write 16-bit PCM WAV.
```

Each clean source contributes one default rendering (`configs/default.json`) and randomized renderings sampled from `configs/randomized.json` via `sample_sinewave_config(seed, item_id, variant_index)`.

## 2. Same-Source Non-Illusion Decoy (`decoy.py`)

To prevent low-level acoustic matching (duration, RMS, or energy envelope) from solving the challenge without illusion recognition, IllusionAudio derives a same-source non-illusion decoy:

$$d = \mathcal{A}(x; \eta), \qquad \eta \sim H$$

Conceptual pipeline implemented in `render_decoy_file`:

```text
Input: clean mono WAV x at sample rate fs, integer seed (or explicit DecoyConfig)
1. Validate minimum input length (>= 16 samples) and band-pass feasibility against Nyquist frequency.
2. Sample cutoffs (low_hz, high_hz) and SNR (snr_db) deterministically from configs/randomized.json["decoy"].
3. Apply 2nd-order zero-phase SOS Butterworth band-pass filtering.
4. Add deterministic zero-mean Gaussian noise scaled to achieve RMS-relative SNR.
5. Peak-normalize to 0.5 and write 16-bit PCM WAV.
```

## 3. Exact-Subset Challenge Construction (`challenges.py`)

Rather than requiring typed transcription, IllusionAudio presents a clean reference clip alongside 3 or 4 replayable candidate options and asks the user to select the exact subset of matching sine-wave variants:

- Supported configurations: `3-choose-1`, `3-choose-2`, `4-choose-1`, `4-choose-2`.
- Excluded configuration: `4-choose-3` (rejected by `build_challenge` and `validate_challenge` because it reduces to spotting one odd option).
- Uniqueness invariant: all candidate audio paths must be distinct from one another and distinct from the clean reference path.
- Determinism: option ordering and label assignment (`A`..`C` or `A`..`D`) are shuffled deterministically using SHA-256-derived child seeds (`stable_seed`).

## Deterministic Randomness (`config.py`)

All stochastic choices (randomized sine-wave parameters, decoy parameters, decoy Gaussian noise, and option shuffling) derive unsigned 64-bit child seeds from explicit integer seeds and structured context tuples via SHA-256 (`stable_seed`), ensuring bit-reproducible local behavior across runs.
