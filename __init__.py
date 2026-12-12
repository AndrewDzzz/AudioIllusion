"""
Sinewave Speech Synthesis Package

A modular implementation of sinewave speech synthesis using Linear Predictive Coding (LPC).
"""

__version__ = "1.0.0"
__author__ = "Sinewave Speech Team"

from illusionaudio import SinewaveConfig
from lpc_analysis import formants_from_lsp, get_lsp, lpc
from main import process_file
from signal_processing import load_wave, postprocess_audio, preprocess_audio, save_wave
from synthesis import SinewaveSynthesizer, sinethesise, sinethesise_alternative

__all__ = [
    "SinewaveConfig",
    "SinewaveSynthesizer",
    "formants_from_lsp",
    "get_lsp",
    "load_wave",
    "lpc",
    "postprocess_audio",
    "preprocess_audio",
    "process_file",
    "save_wave",
    "sinethesise",
    "sinethesise_alternative",
]
