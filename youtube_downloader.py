#!/usr/bin/env python3
"""
Download a YouTube video to local disk using yt-dlp.

Usage examples:
  python youtube_downloader.py "https://www.youtube.com/watch?v=VIDEO_ID"
  python youtube_downloader.py "https://www.youtube.com/watch?v=VIDEO_ID" -o ./downloads
  python youtube_downloader.py "https://www.youtube.com/watch?v=VIDEO_ID" -o ./downloads -n my_video
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

try:
    import yt_dlp
except ImportError:
    print("Missing dependency: yt-dlp. Install it with: pip install yt-dlp", file=sys.stderr)
    sys.exit(1)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download a YouTube video to local disk.")
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument(
        "-o",
        "--output-dir",
        default="downloads",
        help="Directory to save the video (default: downloads)",
    )
    parser.add_argument(
        "-n",
        "--name",
        default=None,
        help="Optional output filename without extension (default: use video title)",
    )
    parser.add_argument(
        "--format",
        dest="video_format",
        default="bestvideo+bestaudio/best",
        help="yt-dlp format string (default: bestvideo+bestaudio/best)",
    )
    parser.add_argument(
        "--cookies-from-browser",
        default=None,
        help="Browser to read cookies from (e.g. chrome, edge, firefox)",
    )
    parser.add_argument(
        "--cookies",
        dest="cookie_file",
        default=None,
        help="Path to a Netscape cookies.txt file",
    )
    parser.add_argument(
        "--js-runtime",
        choices=["auto", "node", "bun", "deno", "quickjs", "none"],
        default="auto",
        help="JavaScript runtime for YouTube extraction (default: auto)",
    )
    parser.add_argument(
        "--playlist-mode",
        choices=["auto", "single", "playlist"],
        default="auto",
        help="auto: download playlist only when URL includes one; single: force one video; playlist: force full playlist",
    )
    resume_group = parser.add_mutually_exclusive_group()
    resume_group.add_argument(
        "--resume",
        dest="resume",
        action="store_true",
        help="Resume partial downloads when possible (default).",
    )
    resume_group.add_argument(
        "--no-resume",
        dest="resume",
        action="store_false",
        help="Do not resume partial downloads; restart from scratch.",
    )
    parser.set_defaults(resume=True)
    return parser.parse_args()


def should_download_playlist(url: str, playlist_mode: str) -> bool:
    if playlist_mode == "playlist":
        return True
    if playlist_mode == "single":
        return False

    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    has_list_param = bool(query.get("list"))
    is_playlist_path = parsed.path.rstrip("/").endswith("/playlist")
    return has_list_param or is_playlist_path


def sanitize_windows_title(value: str) -> str:
    ascii_value = value.encode("ascii", "ignore").decode("ascii")
    ascii_value = re.sub(r"\s+", "_", ascii_value.strip())
    ascii_value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", ascii_value)
    ascii_value = re.sub(r"[^A-Za-z0-9._-]", "", ascii_value)
    ascii_value = re.sub(r"_+", "_", ascii_value).strip(" ._-")
    return ascii_value or "video"


def ensure_unique_stem(directory: Path, stem: str, used_stems: set[str]) -> str:
    candidate = stem
    duplicate_index = 1
    while candidate in used_stems or any(directory.glob(f"{candidate}.*")):
        candidate = f"{stem}_{duplicate_index:02d}"
        duplicate_index += 1
    used_stems.add(candidate)
    return candidate


def resolve_js_runtimes(js_runtime: str) -> dict[str, dict[str, str]]:
    if js_runtime == "none":
        return {}

    runtime_candidates = [js_runtime] if js_runtime != "auto" else ["node", "bun", "deno", "quickjs"]
    for runtime in runtime_candidates:
        runtime_path = shutil.which(runtime)
        if runtime_path:
            return {runtime: {"path": runtime_path}}
    return {}


def build_ydl_options(
    video_format: str,
    js_runtimes: dict[str, dict[str, str]],
    cookies_from_browser: str | None,
    cookie_file: str | None,
    resume: bool,
) -> dict:
    ydl_opts = {
        "format": video_format,
        "merge_output_format": "mp4",
        "continuedl": resume,
        "restrictfilenames": False,
        "windowsfilenames": True,
        "quiet": False,
        "js_runtimes": js_runtimes,
        "remote_components": ["ejs:github"],
        "extractor_args": {
            "youtube": {
                # Prefer web client to avoid android/ios/tv PO-token warnings.
                "player_client": ["web"],
            }
        },
    }
    if cookies_from_browser:
        ydl_opts["cookiesfrombrowser"] = (cookies_from_browser.lower(), None, None, None)
    if cookie_file:
        ydl_opts["cookiefile"] = str(Path(cookie_file).expanduser().resolve())
    return ydl_opts


def get_info(url: str, ydl_opts: dict) -> dict:
    info_opts = dict(ydl_opts)
    info_opts["quiet"] = True
    with yt_dlp.YoutubeDL(info_opts) as ydl:
        return ydl.extract_info(url, download=False)


def download_video(
    url: str,
    output_dir: Path,
    name: str | None,
    video_format: str,
    cookies_from_browser: str | None,
    cookie_file: str | None,
    js_runtime: str,
    playlist_mode: str,
    resume: bool,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    js_runtimes = resolve_js_runtimes(js_runtime)
    download_playlist = should_download_playlist(url, playlist_mode)
    ydl_base_opts = build_ydl_options(video_format, js_runtimes, cookies_from_browser, cookie_file, resume)
    if not js_runtimes:
        print(
            "Warning: no JS runtime found. Install Node.js and rerun, or pass --js-runtime none to silence this.",
            file=sys.stderr,
        )

    if download_playlist:
        if name:
            print("Info: ignoring --name in playlist mode to avoid overwriting files.", file=sys.stderr)

        playlist_info = get_info(url, {**ydl_base_opts, "noplaylist": False})
        entries = [entry for entry in (playlist_info.get("entries") or []) if entry]
        playlist_id = sanitize_windows_title(str(playlist_info.get("id") or "playlist"))
        playlist_dir = output_dir / f"playlist_{playlist_id}"
        playlist_dir.mkdir(parents=True, exist_ok=True)
        used_stems: set[str] = set()
        print(f"Playlist detected: {len(entries)} videos")
        print(f"Output directory: {playlist_dir}")

        for idx, entry in enumerate(entries, start=1):
            entry_url = entry.get("webpage_url")
            if not entry_url and entry.get("id"):
                entry_url = f"https://www.youtube.com/watch?v={entry['id']}"
            if not entry_url:
                raise yt_dlp.utils.DownloadError(f"Missing URL for playlist entry #{idx}")

            raw_title = str(entry.get("title") or entry.get("id") or f"video_{idx:02d}")
            safe_title = sanitize_windows_title(raw_title)
            stem = ensure_unique_stem(playlist_dir, f"{idx:02d} - {safe_title}", used_stems)
            outtmpl = str(playlist_dir / f"{stem}.%(ext)s")
            print(f"Downloading {idx}/{len(entries)}: {stem}")

            entry_opts = dict(ydl_base_opts)
            entry_opts.update(
                {
                    "noplaylist": True,
                    "ignoreerrors": False,
                    "outtmpl": outtmpl,
                }
            )
            with yt_dlp.YoutubeDL(entry_opts) as ydl:
                result_code = ydl.download([entry_url])
            if result_code != 0:
                raise yt_dlp.utils.DownloadError(f"Failed playlist entry #{idx}: {entry_url}")
        return

    if name:
        base_stem = sanitize_windows_title(name)
    else:
        single_info = get_info(url, {**ydl_base_opts, "noplaylist": True})
        base_stem = sanitize_windows_title(str(single_info.get("title") or "video"))
    stem = ensure_unique_stem(output_dir, base_stem, set())
    single_opts = dict(ydl_base_opts)
    single_opts.update(
        {
            "noplaylist": True,
            "ignoreerrors": False,
            "outtmpl": str(output_dir / f"{stem}.%(ext)s"),
        }
    )
    with yt_dlp.YoutubeDL(single_opts) as ydl:
        result_code = ydl.download([url])
    if result_code != 0:
        raise yt_dlp.utils.DownloadError(f"Failed downloading video: {url}")


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir).expanduser().resolve()

    try:
        download_video(
            args.url,
            output_dir,
            args.name,
            args.video_format,
            args.cookies_from_browser,
            args.cookie_file,
            args.js_runtime,
            args.playlist_mode,
            args.resume,
        )
        print(f"Download complete. Saved to: {output_dir}")
    except yt_dlp.utils.DownloadError as err:
        print(f"Download failed: {err}", file=sys.stderr)
        print(
            "Tip: if the video is age/region/account restricted, try --cookies-from-browser chrome (or your browser).",
            file=sys.stderr,
        )
        sys.exit(1)
    except Exception as err:  # pragma: no cover
        print(f"Unexpected error: {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
