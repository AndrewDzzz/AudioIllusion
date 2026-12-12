"""Public interface for the IllusionAudio renderer."""

from .challenges import build_challenge, validate_challenge
from .config import SinewaveConfig, load_config, stable_seed
from .decoy import DecoyConfig, render_decoy_file
from .renderer import render_file
from .sampling import sample_sinewave_config

__all__ = [
    "DecoyConfig",
    "SinewaveConfig",
    "build_challenge",
    "load_config",
    "render_decoy_file",
    "render_file",
    "sample_sinewave_config",
    "stable_seed",
    "validate_challenge",
]
