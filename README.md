# YouTube Downloader

A Python-based YouTube downloader built on `yt-dlp`.

## Disclaimer

- This project is for educational purposes only.
- It is written for schools or colleges where internet access may be restricted, and content may need to be accessed in an approved offline manner.
- Please use this tool mindfully and responsibly.
- All videos are subject to the copyrights, terms, and policies of YouTube and their original creators.
- This project is not affiliated with, endorsed by, sponsored by, or approved by YouTube or Google.
- You are responsible for complying with local laws, your institution rules, and YouTube Terms of Service.

## Features

- Download a single video or an entire playlist
- Auto-detect playlist URLs (`--playlist-mode auto`)
- Windows-safe filename sanitization
- Duplicate filename handling (`_01`, `_02`, ...)
- Optional cookies support for restricted videos
- JS runtime support for modern YouTube extraction
- Resume or restart partial downloads (`--resume` / `--no-resume`)

## Requirements

- Python 3.10+
- `ffmpeg` installed and available on `PATH` (recommended for best format handling)

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Usage

### Single video

```powershell
.\.venv\Scripts\python.exe .\youtube_downloader.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

### Playlist (auto-detected from URL)

```powershell
.\.venv\Scripts\python.exe .\youtube_downloader.py "https://www.youtube.com/watch?v=VIDEO_ID&list=PLAYLIST_ID"
```

### Force mode

```powershell
.\.venv\Scripts\python.exe .\youtube_downloader.py "<url>" --playlist-mode single
.\.venv\Scripts\python.exe .\youtube_downloader.py "<url>" --playlist-mode playlist
```

### Resume options

```powershell
.\.venv\Scripts\python.exe .\youtube_downloader.py "<url>" --resume
.\.venv\Scripts\python.exe .\youtube_downloader.py "<url>" --no-resume
```

### Restricted/age-gated videos

```powershell
.\.venv\Scripts\python.exe .\youtube_downloader.py "<url>" --cookies-from-browser chrome
```

Or use a cookies file:

```powershell
.\.venv\Scripts\python.exe .\youtube_downloader.py "<url>" --cookies .\cookies.txt
```

## Output

- Default output directory: `downloads`
- Playlist downloads are grouped into folders like:
  - `downloads/playlist_<playlist_id>/`

## Notes

- Use `--help` to see all options:

```powershell
.\.venv\Scripts\python.exe .\youtube_downloader.py --help
```

## License

This repository is licensed under the MIT License. See `LICENSE`.
