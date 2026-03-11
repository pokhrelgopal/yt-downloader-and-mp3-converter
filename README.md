# YouTube MP3 Downloader

Batch download YouTube videos as MP3 files using parallel workers.

## Prerequisites

- Python 3.10+
- FFmpeg

### Install FFmpeg

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg

# Windows
# Download from https://ffmpeg.org/download.html and add to PATH
```

## Setup

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install yt-dlp rich
```

## Usage

1. Add YouTube URLs to `links.py`:

```python
YOUTUBE_LINKS = [
    "https://www.youtube.com/watch?v=VIDEO_ID_1",
    "https://www.youtube.com/watch?v=VIDEO_ID_2",
]
```

2. Run:

```bash
python main.py
```

Downloaded MP3 files will be saved to the `music/` directory.

## Configuration

Edit these variables in `main.py`:

| Variable        | Default | Description               |
| --------------- | ------- | ------------------------- |
| `MAX_WORKERS`   | `40`    | Parallel download threads |
| `AUDIO_BITRATE` | `192`   | MP3 bitrate (kbps)        |
| `MUSIC_DIR`     | `music` | Output directory          |
