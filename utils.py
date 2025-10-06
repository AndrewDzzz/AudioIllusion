"""
Safe-SWS Utility Functions Module
Contains helper functions and configuration management
"""

import os
import sys
from pathlib import Path


def validate_input_file(input_path):
    """
    Validate that input file exists and is readable
    
    Parameters:
    -----------
    input_path : str or Path
        Path to input file
        
    Returns:
    --------
    Path
        Validated Path object
        
    Raises:
    -------
    FileNotFoundError
        If file doesn't exist
    """
    input_path = Path(input_path)
    if not input_path.exists():
        raise FileNotFoundError(f"Cannot open {input_path} for reading.")
    return input_path


def generate_output_path(input_path, output_path=None, suffix="_sws"):
    """
    Generate output file path if not provided
    
    Parameters:
    -----------
    input_path : str or Path
        Input file path
    output_path : str or Path, optional
        Explicit output path
    suffix : str
        Suffix to add to filename if generating automatically
        
    Returns:
    --------
    Path
        Output file path
    """
    if output_path is None:
        input_path = Path(input_path)
        output_path = input_path.parent / f"{input_path.stem}{suffix}{input_path.suffix}"
    return Path(output_path)


def print_progress(message):
    """
    Print progress message to console
    
    Parameters:
    -----------
    message : str
        Message to print
    """
    print(message)


class SinewaveConfig:
    """
    Configuration class for safe sinewave speech parameters (speech_focus mode)
    """
    
    def __init__(self):
        """Initialize with speech_focus parameters"""
        self.low = 100.0
        self.high = 3000.0
        self.order = 6
        self.bw_amp = 50.0
        self.decimate = 6
        self.window = 300
        self.overlap = 0.3
        
    def set_parameters(self, **kwargs):
        """
        Set configuration parameters
        
        Parameters:
        -----------
        **kwargs
            Parameter values to set
        """
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
            else:
                raise ValueError(f"Unknown parameter: {key}")
    
    def get_dict(self):
        """
        Get configuration as dictionary
        
        Returns:
        --------
        dict
            Configuration parameters
        """
        return {
            'low': self.low,
            'high': self.high,
            'order': self.order,
            'bw_amp': self.bw_amp,
            'decimate': self.decimate,
            'window': self.window,
            'overlap': self.overlap
        }
    
    def validate(self):
        """
        Validate configuration parameters
        
        Raises:
        -------
        ValueError
            If any parameter is invalid
        """
        if self.low <= 0:
            raise ValueError("Low frequency cutoff must be positive")
        if self.high <= self.low:
            raise ValueError("High frequency cutoff must be greater than low cutoff")
        if self.order < 1:
            raise ValueError("Order must be at least 1")
        if self.decimate < 1:
            raise ValueError("Decimation factor must be at least 1")
        if self.window < 1:
            raise ValueError("Window size must be at least 1")
        if not (0 < self.overlap < 1):
            raise ValueError("Overlap must be between 0 and 1")


def create_argument_parser():
    """
    Create command line argument parser
    
    Returns:
    --------
    argparse.ArgumentParser
        Configured argument parser
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Safe-SWS: Convert audio files to safe sinewave speech using LPC analysis"
    )
    
    # Required arguments
    parser.add_argument(
        "input_wav", 
        help="The input file (WAV or MP3 format)"
    )
    parser.add_argument(
        "output_wav",
        nargs="?",
        help="The output file to write to; defaults to <input>_sws.wav",
        default=None,
    )
    
    # Filter parameters
    parser.add_argument(
        "--low", 
        help="Lowpass filter cutoff. Default 100.", 
        type=float, 
        default=100
    )
    parser.add_argument(
        "--high", 
        help="Highpass filter cutoff. Default 3000.", 
        type=float, 
        default=3000
    )
    
    # Synthesis parameters
    parser.add_argument(
        "--order", "-o", 
        help="Number of components in synthesis. Default 6.", 
        default=6, 
        type=int
    )
    parser.add_argument(
        "--bw_amp",  
        help="Amplitude scaling by bandwidth; larger values flatten amplitude; smaller values emphasise stronger formants. Default 50.", 
        default=50, 
        type=float
    )
    parser.add_argument(
        "--decimate", "-d", 
        help="Sample rate decimation before analysis. Default 6.", 
        default=6, 
        type=int
    )
    parser.add_argument(
        "--window",
        "-w",
        type=int,
        help="LPC window size; smaller means faster changing signal; larger is smoother. Default 300.",
        default=300,
    )
    parser.add_argument(
        "--overlap", "-l", 
        help="Window overlap, as fraction of the window length. Default 0.3", 
        default=0.3, 
        type=float,
    )
    
    return parser


def parse_arguments(args=None):
    """
    Parse command line arguments and return configuration
    
    Parameters:
    -----------
    args : list, optional
        Command line arguments (defaults to sys.argv[1:])
        
    Returns:
    --------
    tuple
        (config, input_path, output_path)
    """
    parser = create_argument_parser()
    parsed_args = parser.parse_args(args)
    
    # Create configuration
    config = SinewaveConfig()
    config.set_parameters(
        low=parsed_args.low,
        high=parsed_args.high,
        order=parsed_args.order,
        bw_amp=parsed_args.bw_amp,
        decimate=parsed_args.decimate,
        window=parsed_args.window,
        overlap=parsed_args.overlap
    )
    
    # Validate configuration
    config.validate()
    
    # Process file paths
    input_path = validate_input_file(parsed_args.input_wav)
    output_path = generate_output_path(input_path, parsed_args.output_wav)
    
    return config, input_path, output_path
