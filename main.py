"""
YouTube Parallel Downloader & MP3 Converter
Requirements:
    pip install yt-dlp rich

You also need FFmpeg installed on your system:
    - macOS:   brew install ffmpeg
    - Ubuntu:  sudo apt install ffmpeg
    - Windows: download from https://ffmpeg.org/download.html and add to PATH
"""

import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
import yt_dlp
from rich.console import Console
from rich.progress import (
    Progress, SpinnerColumn, BarColumn, TextColumn,
    TimeElapsedColumn, MofNCompleteColumn,
)
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from links import YOUTUBE_LINKS

# CONFIGURATION 
MUSIC_DIR = "music"
MAX_WORKERS = 40
AUDIO_FORMAT = "mp3"
AUDIO_BITRATE = "192"

console = Console()
results_lock = Lock()
results = []


def setup_directories():
    os.makedirs(MUSIC_DIR, exist_ok=True)


def download_and_convert(url: str, progress, overall_task, dl_task) -> dict:
    """Download a YouTube video's audio and convert to MP3."""
    result = {"url": url, "title": None, "status": "failed", "error": None}

    def yt_progress_hook(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes", 0)
            if total > 0:
                progress.update(dl_task, completed=downloaded, total=total)
            speed = d.get("speed")
            if speed:
                speed_mb = speed / (1024 * 1024)
                progress.update(
                    dl_task,
                    description=f"[cyan]  ↓ {speed_mb:.1f} MB/s",
                )
        elif d["status"] == "finished":
            progress.update(dl_task, description="[yellow]  ⚙ Converting...")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(MUSIC_DIR, "%(title)s.%(ext)s"),
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": AUDIO_FORMAT,
            "preferredquality": AUDIO_BITRATE,
        }],
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [yt_progress_hook],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl: #type: ignore
            info = ydl.extract_info(url, download=True)
            title = info.get("title", url)
            result["title"] = title
            result["status"] = "success"
            progress.update(dl_task, description=f"[green]  ✓ {title[:45]}") #type: ignore
    except Exception as e:
        result["error"] = str(e)
        progress.update(dl_task, description=f"[red]  ✗ {url[-20:]}")

    with results_lock:
        results.append(result)

    progress.advance(overall_task)
    return result


def print_summary(elapsed: float):
    success = [r for r in results if r["status"] == "success"]
    failed = [r for r in results if r["status"] == "failed"]

    console.print()

    table = Table(
        title="Download Results",
        title_style="bold white",
        border_style="dim",
        show_lines=False,
    )
    table.add_column("#", style="dim", width=4, justify="right")
    table.add_column("Title", style="white", max_width=50)
    table.add_column("Status", justify="center", width=10)

    for i, r in enumerate(results, 1):
        name = r["title"] or r["url"][-30:]
        if r["status"] == "success":
            status = Text("✓ Done", style="bold green")
        else:
            status = Text("✗ Fail", style="bold red")
        table.add_row(str(i), name, status)

    console.print(table)

    summary_lines = [
        f"[bold]Total:[/]       {len(results)} songs",
        f"[bold green]Success:[/]     {len(success)}",
        f"[bold red]Failed:[/]      {len(failed)}",
        f"[bold]Time:[/]        {elapsed:.1f}s",
        f"[bold]Saved to:[/]    {os.path.abspath(MUSIC_DIR)}",
    ]

    if failed:
        summary_lines.append("\n[bold red]Failed downloads:[/]")
        for r in failed:
            err = r["error"][:60] if r["error"] else "Unknown"
            summary_lines.append(f"  [dim]•[/] {r['url']}\n    [red]{err}[/]")

    console.print(Panel(
        "\n".join(summary_lines),
        title="[bold]Summary[/]",
        border_style="blue",
        padding=(1, 2),
    ))


def main():
    setup_directories()

    if not YOUTUBE_LINKS:
        console.print("[red]No links found in links.py![/]")
        return

    console.print(Panel(
        f"[bold cyan]YouTube MP3 Downloader[/]\n"
        f"[dim]{len(YOUTUBE_LINKS)} songs • {MAX_WORKERS} workers • {AUDIO_BITRATE}kbps {AUDIO_FORMAT.upper()}[/]",
        border_style="cyan",
        padding=(1, 2),
    ))

    start = time.time()

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(bar_width=30),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        console=console,
        expand=False,
    ) as progress:

        overall_task = progress.add_task(
            "Overall Progress", total=len(YOUTUBE_LINKS)
        )

        # Create a sub-task per download for individual progress
        dl_tasks = {}
        for i, url in enumerate(YOUTUBE_LINKS, 1):
            short = url.split("=")[-1][:11]
            task_id = progress.add_task(
                f"  ⏳ Queued ({short})", total=None, visible=True
            )
            dl_tasks[url] = task_id

        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = {
                executor.submit(
                    download_and_convert, url, progress,
                    overall_task, dl_tasks[url]
                ): url
                for url in YOUTUBE_LINKS
            }
            for future in as_completed(futures):
                future.result()

    print_summary(time.time() - start)


if __name__ == "__main__":
    main()