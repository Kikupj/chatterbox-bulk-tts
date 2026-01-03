#!/usr/bin/env python3
"""
Bulk TTS generation using Replicate's Chatterbox Turbo model.
Reads a text file, splits it into chunks (max 500 chars), and generates audio segments.
"""

import os
import re
import time
import argparse
from pathlib import Path
import replicate


def split_text_into_chunks(text, max_chars=500):
    """
    Split text into chunks respecting the 500 character limit.
    Tries to split at sentence boundaries when possible.

    Args:
        text: Full text to split
        max_chars: Maximum characters per chunk (default: 500)

    Returns:
        List of text chunks
    """
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text.strip())

    if len(text) <= max_chars:
        return [text]

    chunks = []
    current_chunk = ""

    # Split by sentences (periods, exclamation marks, question marks)
    sentences = re.split(r'([.!?]+\s+)', text)

    for i in range(0, len(sentences), 2):
        sentence = sentences[i]
        punctuation = sentences[i + 1] if i + 1 < len(sentences) else ""

        full_sentence = sentence + punctuation

        # If adding this sentence would exceed limit
        if len(current_chunk) + len(full_sentence) > max_chars:
            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = full_sentence
            else:
                # Single sentence is too long, split by words
                words = sentence.split()
                temp_chunk = ""
                for word in words:
                    if len(temp_chunk) + len(word) + 1 <= max_chars:
                        temp_chunk += (word + " ")
                    else:
                        if temp_chunk:
                            chunks.append(temp_chunk.strip() + punctuation)
                        temp_chunk = word + " "
                if temp_chunk:
                    current_chunk = temp_chunk.strip() + punctuation
        else:
            current_chunk += full_sentence

    if current_chunk:
        chunks.append(current_chunk.strip())

    return chunks


def generate_audio_segment(text, output_path, voice="Andy", temperature=0.8, seed=None,
                          top_p=0.95, top_k=1000, repetition_penalty=1.2):
    """
    Generate a single audio segment using Replicate API.

    Args:
        text: Text to synthesize (max 500 chars)
        output_path: Where to save the audio file
        voice: Voice preset to use
        temperature: Temperature for generation
        seed: Random seed for reproducibility
        top_p: Nucleus sampling threshold
        top_k: Top-k sampling value
        repetition_penalty: Repetition penalty value

    Returns:
        Path to generated audio file
    """
    print(f"  Generating: {output_path.name}")
    print(f"    Text: {text[:50]}..." if len(text) > 50 else f"    Text: {text}")

    input_params = {
        "text": text,
        "voice": voice,
        "temperature": temperature,
        "top_p": top_p,
        "top_k": top_k,
        "repetition_penalty": repetition_penalty,
    }

    if seed is not None:
        input_params["seed"] = seed

    # Run prediction
    output = replicate.run(
        "resemble-ai/chatterbox-turbo",
        input=input_params
    )

    # Download the audio file
    import urllib.request
    urllib.request.urlretrieve(output, str(output_path))

    print(f"  ✓ Saved: {output_path.name}")
    return output_path


def process_text_file(input_file, output_dir, voice="Andy", temperature=0.8,
                      seed=None, base_filename=None, pause_between=1.0,
                      top_p=0.95, top_k=1000, repetition_penalty=1.2):
    """
    Process a text file and generate audio segments.

    Args:
        input_file: Path to input text file
        output_dir: Directory to save audio segments
        voice: Voice preset to use
        temperature: Temperature for generation
        seed: Random seed for reproducibility
        base_filename: Base name for output files (default: input filename)
        pause_between: Pause between API calls in seconds
        top_p: Nucleus sampling threshold
        top_k: Top-k sampling value
        repetition_penalty: Repetition penalty value

    Returns:
        List of generated audio file paths
    """
    # Read input text
    input_path = Path(input_file)
    with open(input_path, 'r', encoding='utf-8') as f:
        text = f.read()

    # Split into chunks
    chunks = split_text_into_chunks(text)
    print(f"Split text into {len(chunks)} chunks")

    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Determine base filename
    if base_filename is None:
        base_filename = input_path.stem

    # Generate audio for each chunk
    generated_files = []

    for i, chunk in enumerate(chunks, 1):
        # Create filename: base-1.wav, base-2.wav, etc.
        if len(chunks) == 1:
            output_file = output_path / f"{base_filename}.wav"
        else:
            output_file = output_path / f"{base_filename}-{i}.wav"

        # Generate audio
        try:
            generate_audio_segment(
                chunk,
                output_file,
                voice=voice,
                temperature=temperature,
                seed=seed,
                top_p=top_p,
                top_k=top_k,
                repetition_penalty=repetition_penalty
            )
            generated_files.append(output_file)

            # Pause between API calls to avoid rate limiting
            if i < len(chunks) and pause_between > 0:
                time.sleep(pause_between)

        except Exception as e:
            print(f"  ✗ Error generating {output_file.name}: {e}")
            continue

    return generated_files


def main():
    parser = argparse.ArgumentParser(
        description='Bulk TTS generation using Replicate Chatterbox Turbo'
    )
    parser.add_argument(
        'input_file',
        help='Input text file to convert to speech'
    )
    parser.add_argument(
        '-o', '--output-dir',
        default='./output',
        help='Output directory for audio segments (default: ./output)'
    )
    parser.add_argument(
        '-v', '--voice',
        default='Andy',
        help='Voice preset to use (default: Andy)'
    )
    parser.add_argument(
        '-t', '--temperature',
        type=float,
        default=0.8,
        help='Temperature for generation (0.05-2.0, default: 0.8)'
    )
    parser.add_argument(
        '--seed',
        type=int,
        help='Random seed for reproducibility'
    )
    parser.add_argument(
        '-n', '--name',
        help='Base filename for output (default: input filename)'
    )
    parser.add_argument(
        '-p', '--pause',
        type=float,
        default=1.0,
        help='Pause between API calls in seconds (default: 1.0)'
    )
    parser.add_argument(
        '--top-p',
        type=float,
        default=0.95,
        help='Nucleus sampling threshold (0.5-1.0, default: 0.95)'
    )
    parser.add_argument(
        '--top-k',
        type=int,
        default=1000,
        help='Top-k sampling value (1-2000, default: 1000)'
    )
    parser.add_argument(
        '--repetition-penalty',
        type=float,
        default=1.2,
        help='Repetition penalty (1.0-2.0, default: 1.2)'
    )

    args = parser.parse_args()

    # Check if input file exists
    if not Path(args.input_file).exists():
        print(f"Error: Input file '{args.input_file}' not found")
        return 1

    # Check for API token
    if not os.environ.get('REPLICATE_API_TOKEN'):
        print("Error: REPLICATE_API_TOKEN environment variable not set")
        print("Get your token at: https://replicate.com/account/api-tokens")
        return 1

    print(f"Processing: {args.input_file}")
    print(f"Output directory: {args.output_dir}")
    print(f"Voice: {args.voice}")
    print()

    # Process the file
    generated_files = process_text_file(
        args.input_file,
        args.output_dir,
        voice=args.voice,
        temperature=args.temperature,
        seed=args.seed,
        base_filename=args.name,
        pause_between=args.pause,
        top_p=args.top_p,
        top_k=args.top_k,
        repetition_penalty=args.repetition_penalty
    )

    print()
    print(f"✓ Generated {len(generated_files)} audio segment(s)")

    if len(generated_files) > 1:
        print()
        print("To concatenate these segments, run:")
        print(f"  python concatenate_audio_segments.py -d {args.output_dir}")

    return 0


if __name__ == '__main__':
    exit(main())
