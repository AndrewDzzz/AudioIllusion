"""
Safe-SWS: Safe Sinewave Speech Synthesis
Entry point for the safe sinewave speech application
"""

import sys
from utils import parse_arguments, print_progress
from signal_processing import preprocess_audio, postprocess_audio, save_wave
from synthesis import SinewaveSynthesizer


def main():
    """
    Main function for sinewave speech synthesis
    """
    try:
        # Parse command line arguments and get configuration
        config, input_path, output_path = parse_arguments()
        
        print_progress(f"Reading {input_path}")
        
        # Preprocess audio (load, filter, decimate)
        wav_filtered, fs = preprocess_audio(
            input_path,
            low=config.low,
            high=config.high,
            decimate=config.decimate
        )
        
        print_progress("Analyzing speech with LPC...")
        
        # Create synthesizer with speech_focus configuration
        synthesizer = SinewaveSynthesizer(
            low=config.low,
            high=config.high,
            order=config.order,
            bw_amp=config.bw_amp,
            decimate=config.decimate,
            window=config.window,
            overlap=config.overlap
        )
        
        modulated = synthesizer.synthesize(
            wav_filtered,
            sr=fs / config.decimate
        )
        
        print_progress("Post-processing synthesized audio...")
        
        # Postprocess audio (upsample, normalize)
        output_wave = postprocess_audio(
            modulated,
            fs,
            decimate=config.decimate
        )
        
        # Save output
        save_wave(output_wave, output_path, fs)
        print_progress(f"Wrote {output_path}")
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def process_file(input_path, output_path=None, **kwargs):
    """
    Process a single file programmatically
    
    Parameters:
    -----------
    input_path : str or Path
        Input WAV file path
    output_path : str or Path, optional
        Output WAV file path
    **kwargs
        Configuration parameters (low, high, order, etc.)
        
    Returns:
    --------
    Path
        Path to output file
    """
    from utils import SinewaveConfig, generate_output_path
    from signal_processing import preprocess_audio, postprocess_audio, save_wave
    
    # Create configuration
    config = SinewaveConfig()
    config.set_parameters(**kwargs)
    config.validate()
    
    # Generate output path if not provided
    output_path = generate_output_path(input_path, output_path)
    
    # Process audio
    wav_filtered, fs = preprocess_audio(
        input_path,
        low=config.low,
        high=config.high,
        decimate=config.decimate
    )
    
    synthesizer = SinewaveSynthesizer(
        frame_len=config.window,
        order=config.order,
        bw_amp=config.bw_amp,
        overlap=config.overlap
    )
    
    modulated = synthesizer.synthesize(
        wav_filtered,
        sr=fs / config.decimate
    )
    
    output_wave = postprocess_audio(
        modulated,
        fs,
        decimate=config.decimate
    )
    
    save_wave(output_wave, output_path, fs)
    return output_path


if __name__ == "__main__":
    main()
