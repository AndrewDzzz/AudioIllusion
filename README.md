# AudioIllusion

Convert speech audio to safe sinewave speech with detection avoidance.

## Install

```bash
pip install numpy scipy librosa
```

## Usage

```bash
# Basic usage
python3 main.py input.wav

# Custom output
python3 main.py input.wav output.wav

# Custom parameters
python3 main.py input.wav --decimate 6 --order 6
```

## Parameters

- `--low`: Low frequency cutoff (default: 100 Hz)
- `--high`: High frequency cutoff (default: 3000 Hz)
- `--order` / `-o`: Number of synthesis components (default: 6)
- `--decimate` / `-d`: Downsampling factor (default: 6)
- `--window` / `-w`: Analysis window size (default: 300)
- `--overlap` / `-l`: Window overlap fraction (default: 0.3)
- `--bw_amp`: Bandwidth amplitude scaling (default: 50.0)

## How It Works

1. Load audio file (WAV/MP3)
2. Apply bandpass filtering and downsampling
3. Extract formant frequencies using LPC analysis
4. Generate sine waves at formant frequencies
5. Upsample and normalize output

The downsampling makes audio unrecognizable to detection systems while maintaining speech intelligibility.
