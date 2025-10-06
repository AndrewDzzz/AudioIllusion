"""
Signal Processing Module
Contains functions for audio file I/O, filtering, and preprocessing
"""

import numpy as np
import scipy.io
import scipy.signal
from pathlib import Path

# Try to import librosa for MP3 support, fallback to scipy if not available
try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False


def load_wave(fname):
    """Load audio file and return normalised in 0,1 range.
    Supports WAV and MP3 files. Convert stereo to mono by simple averaging."""
    fname = Path(fname)
    
    # Check file extension
    if fname.suffix.lower() == '.mp3':
        if not LIBROSA_AVAILABLE:
            raise ImportError("MP3 support requires librosa. Install with: pip install librosa")
        # Load MP3 with librosa
        wave, sr = librosa.load(fname, sr=None, mono=True)
        # Normalize to [0, 1] range
        wave = np.abs(wave) / np.max(np.abs(wave)) * 0.5
        return wave, sr
    else:
        # Load WAV with scipy
        sr, wave = scipy.io.wavfile.read(fname)
        # convert to mono
        if len(wave.shape) > 1:
            wave = np.mean(wave, axis=1)
        return wave / 32767.0, sr


def save_wave(wave, fname, sr):
    """Save wave data to WAV file"""
    scipy.io.wavfile.write(fname, sr, (wave * 32767.0).astype(np.int16))


def bp_filter_and_decimate(x, low, high, fs, decimate=1):
    """Apply [low, high] bandpass to x. Pre-emphasise,
    and then decimate by the given factor.
    Parameters:
        x: [n,] sampled signal
        low, high: cutoff frequencies, in Hz
        fs: sampling rate, in Hz,
        decimate: decimation factor (must be a positive integer)
    """
    # pre-emphasis    
    x = scipy.signal.filtfilt([1.0], np.array([1.0, 0.75]), x)
    
    b, a = scipy.signal.butter(4, Wn=[low, high], btype="band", fs=fs)
    decimated = scipy.signal.filtfilt(b, a, x)[::decimate]
    return decimated


def normalize(x):
    """Normalize signal to 0-0.5 range"""
    return 0.5 * (x / np.max(x))


def upsample(x, factor):
    """Reverse decimation by polyphase upsampling
    by the given (integer) factor"""
    return scipy.signal.resample_poly(x, factor, 1)


def preprocess_audio(input_path, low=250, high=3400, decimate=8):
    """
    Complete preprocessing pipeline for audio files
    
    Parameters:
    -----------
    input_path : str or Path
        Path to input WAV file
    low : float
        Low frequency cutoff (Hz)
    high : float  
        High frequency cutoff (Hz)
    decimate : int
        Decimation factor
        
    Returns:
    --------
    wav_filtered : np.ndarray
        Preprocessed audio signal
    fs : int
        Original sample rate
    """
    # Load audio file
    wav, fs = load_wave(input_path)
    
    # Apply filtering and decimation
    wav_filtered = normalize(bp_filter_and_decimate(
        wav, low, high, fs, decimate=decimate
    ))
    
    return wav_filtered, fs


def postprocess_audio(modulated, fs, decimate=8):
    """
    Complete postprocessing pipeline for synthesized audio
    
    Parameters:
    -----------
    modulated : np.ndarray
        Synthesized audio signal
    fs : int
        Original sample rate
    decimate : int
        Decimation factor used during preprocessing
        
    Returns:
    --------
    output_wave : np.ndarray
        Final processed audio signal
    """
    # Un-decimate and normalize
    up_modulated = normalize(upsample(modulated, decimate))
    return up_modulated
