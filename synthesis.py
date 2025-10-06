"""
Safe-SWS Synthesis Module
Contains functions for safe sinewave speech synthesis
"""

import numpy as np
import scipy.signal
import scipy.interpolate
from lpc_analysis import get_lsp, formants_from_lsp


def sinethesise(wave, frame_len, order, sr=44100, use_lsp=False, noise=1.0, overlap=None, bw_amp=40.0):
    """
    Main sinewave synthesis function
    
    Parameters:
    -----------
    wave : np.ndarray
        Input signal to synthesize
    frame_len : int
        Frame length in samples
    order : int
        LPC order
    sr : int
        Sample rate
    use_lsp : bool
        Whether to use LSP (not used in current implementation)
    noise : float
        Noise level (not used in current implementation)
    overlap : float
        Window overlap as fraction of window length
    bw_amp : float
        Bandwidth amplitude scaling factor
        
    Returns:
    --------
    synthesize : np.ndarray
        Synthesized sinewave speech
    """
    overlap = overlap or 0.5
    frame_overlap = int(frame_len * overlap)
    times, lsps, env_rms = get_lsp(wave, frame_len, order, sr, frame_overlap)
   
    formants, formant_bw = formants_from_lsp(lsps, sr)

    synthesize = np.zeros_like(wave)
    window = scipy.signal.windows.hann(frame_len)
    t = np.arange(0.0, frame_len)
    k = 0    
    for i in range(0, len(wave), frame_overlap):

        if len(synthesize[i : i + frame_len]) == frame_len:
            # noise component
            syn_slice = np.zeros_like(t)

            # resonances
            for band in range(formants.shape[1]):
                freq = formants[k, band]
                bw = formant_bw[k, band]
                amp = np.exp(bw/bw_amp)  # weight sines by inverse bandwidth                
                if freq>90.0:
                    syn_slice += np.sin(freq * (t + i) / (sr / (2 * np.pi))) * amp

            synthesize[i : i + frame_len] += window * syn_slice * env_rms[k]
        k += 1
    return synthesize


def sinethesise_alternative(wave, frame_len, order, sr=44100, use_lsp=False, noise=1.0, overlap=None):
    """
    Alternative synthesis method using interpolation
    
    Parameters:
    -----------
    wave : np.ndarray
        Input signal to synthesize
    frame_len : int
        Frame length in samples
    order : int
        LPC order
    sr : int
        Sample rate
    use_lsp : bool
        Whether to use LSP (not used in current implementation)
    noise : float
        Noise level (not used in current implementation)
    overlap : float
        Window overlap as fraction of window length
        
    Returns:
    --------
    synthesize : np.ndarray
        Synthesized sinewave speech using interpolation
    """
    overlap = overlap or 0.5
    frame_overlap = int(frame_len * overlap)
    times, lsps, env_rms = get_lsp(wave, frame_len, order, sr, frame_overlap)
    t = np.arange(len(wave)) / sr
    synthesize = np.zeros_like(wave)
    n_bands = lsps.shape[1]
    env_int = scipy.interpolate.interp1d(times, env_rms, fill_value='extrapolate', kind='cubic')    
    lsp_int = [scipy.interpolate.interp1d(times, lsps[:,band,:], axis=0, fill_value='extrapolate', kind='nearest') for band in range(n_bands)]
    env = env_int(t)

    for band in range(n_bands):
        lsp_smooth = lsp_int[band](t)
        freq, bw = formants_from_lsp(lsp_smooth, sr)    
        amp = np.exp(bw/60.0)
        synthesize += np.sin(freq * t * (2 * np.pi)) * amp
    
    return synthesize * env


class SinewaveSynthesizer:
    """
    Safe-SWS synthesizer with speech_focus configuration
    """
    
    def __init__(self, **kwargs):
        """
        Initialize synthesizer with speech_focus parameters
        
        Parameters:
        -----------
        **kwargs
            Parameters to override speech_focus defaults
        """
        # Speech focus mode parameters (optimized for speech clarity)
        self.params = {
            'low': 100,
            'high': 3000,
            'order': 6,
            'bw_amp': 50.0,
            'decimate': 6,
            'window': 300,
            'overlap': 0.3
        }
        
        # Override with custom parameters
        if kwargs:
            self.params.update(kwargs)
        
        # Set individual parameters for backward compatibility
        self.frame_len = self.params['window']
        self.order = 2 * self.params['order'] + 2  # Convert to LPC order
        self.bw_amp = self.params['bw_amp']
        self.overlap = self.params['overlap']
        
    def synthesize(self, wave, sr=44100, method='standard'):
        """
        Synthesize sinewave speech from input signal
        
        Parameters:
        -----------
        wave : np.ndarray
            Input audio signal
        sr : int
            Sample rate
        method : str
            Synthesis method ('standard' or 'alternative')
            
        Returns:
        --------
        synthesized : np.ndarray
            Synthesized sinewave speech
        """
        if method == 'standard':
            return sinethesise(
                wave, 
                self.frame_len, 
                self.order, 
                sr=sr,
                bw_amp=self.bw_amp,
                overlap=self.overlap
            )
        elif method == 'alternative':
            return sinethesise_alternative(
                wave,
                self.frame_len,
                self.order,
                sr=sr,
                overlap=self.overlap
            )
        else:
            raise ValueError(f"Unknown synthesis method: {method}")
    
    def set_parameters(self, **kwargs):
        """
        Update synthesizer parameters
        
        Parameters:
        -----------
        **kwargs
            Parameters to update (low, high, order, bw_amp, decimate, window, overlap)
        """
        self.params.update(kwargs)
        self._update_parameters()
    
    def _update_parameters(self):
        """Update individual parameters from params dict"""
        self.frame_len = self.params['window']
        self.order = 2 * self.params['order'] + 2
        self.bw_amp = self.params['bw_amp']
        self.overlap = self.params['overlap']
    
    def get_parameters(self):
        """Get current parameters"""
        return self.params.copy()
