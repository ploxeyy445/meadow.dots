"""Import a single YouTube video and return its gallery cover on stdout."""
import fcntl
import re
import subprocess as sp
import sys
import shutil
import os
import signal
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

def video_id(url):
    url = url.strip()
    parts = urlsplit(url if '://' in url else 'https://' + url)
    host = parts.hostname
    path = parts.path.strip('/')
    key = ''
    if host == 'youtu.be':
        key = path
    elif host in ('youtube.com', 'www.youtube.com', 'm.youtube.com', 'music.youtube.com'):
        if path == 'watch':
            key = parse_qs(parts.query).get('v', [''])[0]
        elif path.partition('/')[0] in ('embed', 'shorts', 'live'):
            key = path.partition('/')[2]
    if parts.scheme not in ('http', 'https') or not re.fullmatch(r'[A-Za-z0-9_-]{11}', key):
        raise ValueError('Paste a YouTube video or Shorts link.')
    return key

notice = None

def notify(message, progress=False):
    global notice
    print(message, file=sys.stderr)
    cmd = ['notify-send', '-p']
    if notice:
        cmd.extend(['-r', notice])
    if progress:
        cmd.extend(['-e', '-t', '7000'])
    try:
        result = sp.run(cmd + ['YouTube wallpaper', message], capture_output=True,
                        text=True, timeout=2)
        if result.stdout.strip().isdigit():
            notice = result.stdout.strip()
    except (OSError, sp.TimeoutExpired):
        pass

def download(key, tmp):
    # Allow enough room for both the original stream and the silent MKV.
    budget = (shutil.disk_usage(tmp).free - 512 * 1024**2) // 2
    if budget <= 0:
        raise ValueError('Free some disk space before importing a wallpaper.')
    # Fetch a time range with FFmpeg, even for videos larger than free space.
    args = ['yt-dlp', '--ignore-config', '--no-playlist', '--no-progress',
            '--no-colors', '--socket-timeout', '20', '--download-sections', '*0-300',
            '--match-filter', '!is_live & !is_upcoming',
            '-f', 'bv[height<=1080]/b[height<=1080]',
            '-o', 'source.%(ext)s', '--', 'https://www.youtube.com/watch?v=' + key]
    log = Path.home() / '.local/state/wallpaper/youtube.log'
    log.parent.mkdir(parents=True, exist_ok=True)
    notify('Getting the first 5 minutes…', True)
    with log.open('w') as output:
        log.chmod(0o600)
        with sp.Popen(args, cwd=tmp, stdout=output, stderr=sp.STDOUT, start_new_session=True) as proc:
            last = reported = time.monotonic()
            size = 0
            try:
                while proc.poll() is None:
                    time.sleep(1)
                    now = time.monotonic()
                    try:
                        done = sum(p.stat().st_size for p in tmp.glob('source.*'))
                    except FileNotFoundError:
                        continue  # yt-dlp renamed its partial file
                    if done > budget:
                        raise ValueError('Not enough disk space for this clip.')
                    if done != size:
                        last, size = now, done
                    if now - last > 120:
                        raise ValueError('Download stalled for two minutes. Check your connection and retry.')
                    if now - reported >= 4:
                        notify(f'First 5 minutes · {size / 1024**2:.0f} MiB received', True)
                        reported = now
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGKILL)
    sources = [p for p in tmp.glob('source.*') if p.suffix in ('.mp4', '.webm', '.mkv', '.mov')]
    if proc.returncode or len(sources) != 1:
        details = log.read_text(errors='replace')
        if 'max-filesize' in details or 'No space left' in details:
            raise ValueError('Not enough disk space for this video.')
        if 'does not pass filter' in details:
            raise ValueError('Choose a recorded video instead of a live stream.')
        if 'Failed to resolve' in details or 'Name or service not known' in details:
            raise ValueError('Cannot reach YouTube. Check your network connection.')
        error = next((s for s in reversed(details.splitlines()) if s.startswith('ERROR:')), '')
        raise ValueError(error[:190] or 'Download failed. See ~/.local/state/wallpaper/youtube.log')
    return sources[0]

def import_clip(key):
    folder = Path.home() / 'Pictures/Wallpapers/YouTube'
    folder.mkdir(parents=True, exist_ok=True)
    cover = folder / (key + '-5min.jpg')
    movie = cover.with_suffix('.mkv')
    if movie.is_file() and cover.is_file():
        return cover
    with (folder / '.import.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with TemporaryDirectory(dir=folder) as tmp:
            source = folder / (key + '.mkv')
            if not source.is_file():
                source = download(key, Path(tmp))
            notify('Preparing the video loop and color palette…', True)
            args = ['ffmpeg', '-nostdin', '-v', 'error', '-i', str(source), '-map', '0:v:0']
            sp.run(args + ['-t', '300', '-c:v', 'copy', '-map_metadata', '-1', 'clip.mkv'],
                   cwd=tmp, check=True, timeout=600)
            sp.run(args + ['-vf', 'thumbnail=48', '-frames:v', '1', '-q:v', '2', 'cover.jpg'],
                   cwd=tmp, check=True, timeout=60)
            (Path(tmp) / 'clip.mkv').replace(movie)
            (Path(tmp) / 'cover.jpg').replace(cover)
    notify('Video saved. Applying wallpaper…', True)
    return cover

if __name__ == '__main__':
    try:
        print(import_clip(video_id(sys.argv[1])))
    except (ValueError, OSError, sp.SubprocessError) as error:
        if isinstance(error, BlockingIOError):
            notify('Another video is downloading.')
        elif isinstance(error, ValueError):
            notify(str(error))
        elif isinstance(error, FileNotFoundError) and error.filename in ('yt-dlp', 'ffmpeg'):
            notify('Install ' + error.filename + ' to import videos.')
        else:
            print(error, file=sys.stderr)
            notify('Video processing failed. Check free space and try another clip.')
        sys.exit(1)
