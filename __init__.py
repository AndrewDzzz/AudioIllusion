"""
Sinewave Speech Synthesis Package

A modular implementation of sinewave speech synthesis using Linear Predictive Coding (LPC).
"""

__version__ = "1.0.0"
__author__ = "Sinewave Speech Team"

from .synthesis import SinewaveSynthesizer, sinethesise, sinethesise_alternative
from .signal_processing import load_wave, save_wave, preprocess_audio, postprocess_audio
from .utils import SinewaveConfig, process_file
from .lpc_analysis import lpc, get_lsp, formants_from_lsp

__all__ = [
    'SinewaveSynthesizer',
    'sinethesise', 
    'sinethesise_alternative',
    'load_wave',
    'save_wave', 
    'preprocess_audio',
    'postprocess_audio',
    'SinewaveConfig',
    'process_file',
    'lpc',
    'get_lsp',
    'formants_from_lsp'
]
