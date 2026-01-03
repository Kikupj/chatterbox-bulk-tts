#!/usr/bin/env python3
"""
Concatenate audio file segments into single files.
Handles files named like: 1.wav, 1-1.wav, 1-2.wav, etc.
Concatenates all segments (1-1, 1-2, ...) into the base file (1.wav).
"""

import os
import re
from pathlib import Path
from collections import defaultdict
from pydub import AudioSegment


def parse_filename(filename):
    """
    Parse audio filename to extract base number and segment number.

    Returns:
        tuple: (base_number, segment_number) or None if doesn't match pattern
        - For "1.wav": (1, None)
        - For "1-1.wav": (1, 1)
        - For "1-2.wav": (1, 2)
    """
    name = Path(filename).stem

    # Match pattern: number or number-number
    match = re.match(r'^(\d+)(?:-(\d+))?$', name)
    if match:
        base_num = int(match.group(1))
        segment_num = int(match.group(2)) if match.group(2) else None
        return (base_num, segment_num)
    return None


def group_audio_files(directory='.', extensions=None):
    """
    Group audio files by their base number.

    Args:
        directory: Directory to scan for audio files
        extensions: List of audio file extensions (default: ['wav', 'mp3'])

    Returns:
        dict: {base_number: {'base': 'file.wav', 'segments': ['1-1.wav', '1-2.wav']}}
    """
    if extensions is None:
        extensions = ['wav', 'mp3']

    groups = defaultdict(lambda: {'base': None, 'segments': []})

    # Scan directory for audio files
    for ext in extensions:
        for filepath in Path(directory).glob(f'*.{ext}'):
            parsed = parse_filename(filepath.name)
            if parsed:
                base_num, segment_num = parsed
                if segment_num is None:
                    # This is a base file (e.g., "1.wav")
                    groups[base_num]['base'] = filepath
                else:
                    # This is a segment file (e.g., "1-1.wav")
                    groups[base_num]['segments'].append((segment_num, filepath))

    # Sort segments by segment number
    for base_num in groups:
        groups[base_num]['segments'].sort(key=lambda x: x[0])

    return groups


def concatenate_segments(base_file, segment_files, output_file, pause_duration=1000):
    """
    Concatenate audio segments into a single file with pauses between segments.

    Args:
        base_file: Path to base audio file (or None if doesn't exist)
        segment_files: List of segment file paths in order
        output_file: Path for the output file
        pause_duration: Duration of silence between segments in milliseconds (default: 1000ms = 1 second)
    """
    audio_segments = []

    # Load base file if it exists
    if base_file and base_file.exists():
        print(f"  Loading base: {base_file.name}")
        audio_segments.append(AudioSegment.from_file(str(base_file)))

    # Load all segment files
    for segment_num, segment_path in segment_files:
        print(f"  Loading segment: {segment_path.name}")
        audio_segments.append(AudioSegment.from_file(str(segment_path)))

    # Concatenate all segments with pauses
    if audio_segments:
        # Create silence segment (1 beat/pause between segments)
        silence = AudioSegment.silent(duration=pause_duration)

        combined = audio_segments[0]
        for segment in audio_segments[1:]:
            combined += silence  # Add pause
            combined += segment  # Add next segment

        # Export combined audio
        output_format = output_file.suffix[1:]  # Remove the dot
        print(f"  Exporting to: {output_file.name}")
        combined.export(str(output_file), format=output_format)
        print(f"  ✓ Created {output_file.name} (with {pause_duration}ms pauses)")


def main():
    """Main function to process audio files."""
    import argparse

    parser = argparse.ArgumentParser(
        description='Concatenate numbered audio file segments into single files.'
    )
    parser.add_argument(
        '-d', '--directory',
        default='.',
        help='Directory to scan for audio files (default: current directory)'
    )
    parser.add_argument(
        '-e', '--extensions',
        nargs='+',
        default=['wav', 'mp3'],
        help='Audio file extensions to process (default: wav mp3)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be done without actually processing files'
    )
    parser.add_argument(
        '-p', '--pause',
        type=int,
        default=1000,
        help='Duration of pause between segments in milliseconds (default: 1000ms = 1 second)'
    )

    args = parser.parse_args()

    # Group files by base number
    print(f"Scanning directory: {args.directory}")
    groups = group_audio_files(args.directory, args.extensions)

    if not groups:
        print("No audio files found matching the pattern.")
        return

    # Process each group
    for base_num in sorted(groups.keys()):
        group = groups[base_num]

        # Skip if no segments to concatenate
        if not group['segments']:
            continue

        base_file = group['base']
        segment_files = group['segments']

        print(f"\nProcessing group {base_num}:")

        if args.dry_run:
            if base_file:
                print(f"  Would concatenate: {base_file.name}")
            for seg_num, seg_path in segment_files:
                print(f"  Would concatenate: {seg_path.name}")
            if base_file:
                print(f"  Would output to: {base_file.name}")
            else:
                # Use extension from first segment
                ext = segment_files[0][1].suffix
                print(f"  Would output to: {base_num}{ext}")
        else:
            # Determine output file
            if base_file:
                output_file = base_file
            else:
                # Use extension from first segment
                ext = segment_files[0][1].suffix
                output_file = Path(args.directory) / f"{base_num}{ext}"

            # Concatenate segments
            concatenate_segments(base_file, segment_files, output_file, args.pause)


if __name__ == '__main__':
    try:
        main()
    except ImportError as e:
        if 'pydub' in str(e):
            print("Error: pydub library is required.")
            print("Install it with: pip install pydub")
            print("\nNote: pydub also requires ffmpeg to be installed on your system.")
        else:
            raise
