# Parameters and Distributions

Machine-readable configurations are the source of truth and are packaged inside `illusionaudio.configs` as well as stored in `configs/`:

- Canonical defaults: `configs/default.json`
- Randomized distributions: `configs/randomized.json`

## Sine-Wave Speech Renderer (`SinewaveConfig`)

| Parameter | JSON Key | Default | Randomized Distribution ($\Psi$) | Notes |
| --- | --- | --- | --- | --- |
| Low cutoff (Hz) | `low_hz` | `100.0` | $\mathcal{U}(75.0, 125.0)$ | 4th-order zero-phase Butterworth band-pass |
| High cutoff (Hz) | `high_hz` | `3000.0` | $\mathcal{U}(2750.0, 3250.0)$ | Must be strictly below input Nyquist |
| Component order ($p$) | `component_order` | `6` | Uniform over $\{5, 6, 7\}$ | Derives LPC order $2p + 2$ (default `14`) |
| Bandwidth scale | `bandwidth_scale` | `50.0` | $\mathcal{U}(40.0, 60.0)$ | Weights component amplitude via $\exp(\text{bw}/\text{scale})$ |
| Decimation factor | `decimation_factor` | `6` | Uniform over $\{5, 6, 7\}$ | Analysis decimation prior to LPC |
| Frame length (samples) | `frame_length` | `300` | Integer-uniform over $[270, 330]$ | Rectangular LPC analysis frame |
| Frame advance | `frame_advance` | `0.30` | $\mathcal{U}(0.25, 0.35)$ | Corresponds to 65--75% overlap; legacy CLI flag is `--overlap` |

### Fixed Signal-Processing Constants

- Pre-emphasis filter: `scipy.signal.filtfilt([1.0], [1.0, 0.75], samples)`
- Band-pass filter: 4th-order zero-phase Butterworth (`scipy.signal.butter` + `filtfilt`)
- Minimum input length: `28` samples (`MINIMUM_INPUT_SAMPLES` in `renderer.py`)
- Synthesis window: Hann window (`scipy.signal.windows.hann`) with overlap-add, no added noise
- Minimum component frequency: `> 90.0 Hz`
- Output format: mono 16-bit signed PCM WAV, peak-normalized to `0.5`

## Same-Source Non-Illusion Decoy (`DecoyConfig`)

| Parameter | JSON Key | Default | Randomized Distribution ($H$) | Notes |
| --- | --- | --- | --- | --- |
| Low cutoff (Hz) | `low_hz` | `105.0` | $\mathcal{U}(70.0, 140.0)$ | 2nd-order zero-phase SOS Butterworth band-pass |
| High cutoff (Hz) | `high_hz` | `3700.0` | $\mathcal{U}(3200.0, 4200.0)$ | Clamped at $0.95 \times f_{\text{Nyquist}}$ |
| Additive noise SNR (dB) | `snr_db` | `37.0` | $\mathcal{U}(32.0, 42.0)$ | Zero-mean Gaussian noise relative to filtered RMS |

- Minimum input length: `16` samples (`MINIMUM_INPUT_SAMPLES` in `decoy.py`)
- Output format: mono 16-bit signed PCM WAV, peak-normalized to `0.5`

## Legacy `main.py` Flag Compatibility

`python3 main.py INPUT [OUTPUT]` retains the original prototype argument names:

- `--low` → `low_hz`
- `--high` → `high_hz`
- `--order` / `-o` → `component_order`
- `--bw_amp` → `bandwidth_scale`
- `--decimate` / `-d` → `decimation_factor`
- `--window` / `-w` → `frame_length`
- `--overlap` / `-l` → `frame_advance` (fraction between successive frame starts, not overlap fraction)
