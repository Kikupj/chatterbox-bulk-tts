# TTS Pipeline - Chatterbox Turbo

A pipeline for generating text-to-speech audio using Replicate's Chatterbox Turbo model and concatenating the segments into a single audio file.

## Overview

This pipeline consists of two scripts:

1. **generate_tts_bulk.py** - Reads a text file, splits it into 500-character chunks, and generates audio segments using the Chatterbox Turbo model
2. **concatenate_audio_segments.py** - Combines the generated audio segments into a single file

## Prerequisites

```bash
pip install replicate pydub
```

You'll also need:
- **ffmpeg** installed on your system (required by pydub)
- **REPLICATE_API_TOKEN** environment variable set with your API token from https://replicate.com/account/api-tokens

## Usage

### Step 1: Generate Audio Segments

```bash
python generate_tts_bulk.py input.txt -o output -v Andy
```

**Arguments:**
- `input_file` - Text file to convert to speech (required)
- `-o, --output-dir` - Output directory for audio segments (default: ./output)
- `-v, --voice` - Voice preset to use (default: Andy)
- `-t, --temperature` - Temperature for generation, 0.05-2.0 (default: 0.8)
- `--seed` - Random seed for reproducibility
- `-n, --name` - Base filename for output files (default: input filename)
- `-p, --pause` - Pause between API calls in seconds (default: 1.0)
- `--top-p` - Nucleus sampling threshold, 0.5-1.0 (default: 0.95)
- `--top-k` - Top-k sampling value, 1-2000 (default: 1000)
- `--repetition-penalty` - Repetition penalty, 1.0-2.0 (default: 1.2)

**Example:**
```bash
python generate_tts_bulk.py story.txt -o story_audio -v Andy -t 0.9 --seed 42
```

This will generate files like:
- `story-1.wav`
- `story-2.wav`
- `story-3.wav`

### Step 2: Concatenate Segments

```bash
python concatenate_audio_segments.py -d output -p 1000
```

**Arguments:**
- `-d, --directory` - Directory containing audio segments (default: current directory)
- `-e, --extensions` - Audio file extensions to process (default: wav mp3)
- `-p, --pause` - Pause duration between segments in milliseconds (default: 1000ms = 1 second)
- `--dry-run` - Preview what would be done without processing

**Example:**
```bash
python concatenate_audio_segments.py -d story_audio -p 500
```

This will combine `story-1.wav`, `story-2.wav`, `story-3.wav` into `story.wav` with 500ms pauses between segments.

## Complete Pipeline Example

```bash
# Set your API token
export REPLICATE_API_TOKEN=your_token_here

# Generate audio segments from text
python generate_tts_bulk.py my_story.txt -o audio_output -v Andy

# Concatenate all segments
python concatenate_audio_segments.py -d audio_output

# The final audio file will be audio_output/my_story.wav
```

## Features

### Text Chunking
The script intelligently splits text at sentence boundaries when possible, respecting the 500-character limit. If a sentence is too long, it splits at word boundaries.

### Paralinguistic Tags
The Chatterbox Turbo model supports special tags you can include in your text:
- `[clear throat]`
- `[sigh]`
- `[sush]`
- `[cough]`
- `[groan]`
- `[sniff]`
- `[gasp]`
- `[chuckle]`
- `[laugh]`

Example: `"Oh, that's hilarious! [chuckle] Let me tell you more."`

### Available Voices
Common preset voices include (check Replicate docs for full list):
- Andy
- Emily
- Sarah
- Mark
- And many more...

## File Naming Convention

The scripts use a numbered naming convention:
- Single segment: `filename.wav`
- Multiple segments: `filename-1.wav`, `filename-2.wav`, `filename-3.wav`

The concatenation script automatically detects this pattern and combines segments in order.

## Tips

- Use `--seed` for reproducible outputs
- Adjust `--temperature` for more/less variation in speech (higher = more varied)
- Use `-p 0` in generate_tts_bulk.py to remove pauses between API calls (not recommended to avoid rate limiting)
- The concatenation script adds pauses between segments - adjust with `-p` flag

## Error Handling

If generation fails for a chunk, the script continues with remaining chunks. Check console output for error messages.

## License

See parent project for license information.
