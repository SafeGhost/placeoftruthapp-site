"""Prepare local App Store movies for a static home page. No network or app sources."""
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
DEST = ROOT / 'assets/pot/film'
SOURCE = PROJECT / 'video'


def digest(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
        return h.hexdigest()


def probe(path):
    info = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-of', 'json', '-show_streams', str(path)
    ]))
    streams = info['streams']
    video = next(s for s in streams if s['codec_type'] == 'video')
    audio = next(s for s in streams if s['codec_type'] == 'audio')
    return video, audio


def encode(source, movie, poster, cache):
    # Preserve montage, resolution and all audio packets. Work on temporary files
    # so an interrupted encode never replaces a previously verified asset.
    video, audio = probe(source)
    seconds = float(video['duration'])
    if not (14 <= seconds <= 16.5 and (video['width'], video['height']) == (1920, 886)
            and audio['codec_name'] == 'aac'):
        raise ValueError(f'Check movie format: {source.name}')
    ff = ['ffmpeg', '-nostdin', '-v', 'error', '-y', '-threads', '2']
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        dest = Path(tmp) / movie.name
        still = Path(tmp) / poster.name
        frame = Path(tmp) / 'poster.png'
        rate = min(1795, int((3860000 * 8 / seconds - int(audio['bit_rate'])) / 1000))
        args = ff + ['-i', str(source), '-map', '0:v:0', '-c:v', 'libx264',
                     '-preset', 'slow', '-threads', '4', '-pix_fmt', 'yuv420p',
                     '-colorspace', 'bt709', '-passlogfile', str(Path(tmp)/'pass')]
        for bitrate in (rate, int(rate * .91)):
            flags = args + ['-b:v', f'{bitrate}k']
            subprocess.run(flags + ['-pass', '1', '-an', '-f', 'null', '-'], check=True)
            subprocess.run(flags + ['-map', '0:a:0', '-c:a', 'copy', '-pass', '2',
                                    '-movflags', '+faststart', str(dest)], check=True)
            if dest.stat().st_size < 4000000:
                break
        else:
            raise ValueError(f'{movie.name} exceeds 4 MB')
        data = dest.read_bytes()
        if data.index(b'moov') >= data.index(b'mdat'):
            raise ValueError('Expected faststart')
        def sound(path):
            return subprocess.check_output(ff + ['-i', str(path), '-map', '0:a:0',
                                                 '-c:a', 'copy', '-f', 'hash', '-hash', 'sha256', '-'])
        v, _ = probe(dest)
        if sound(dest) != sound(source) or any(v[k] != video[k] for k in ('width','height','nb_frames','duration')):
            raise ValueError(f'Unexpected stream change: {source.name}')
        subprocess.run(ff + ['-xerror','-i',str(dest),'-f','null','-'],check=True)
        # The spread of phones with Oracle Cards is at 5.83s in the supplied edit.
        subprocess.run(ff + ['-ss','5.833','-i',str(source),'-frames:v','1','-vf',
                             'scale=1260:582:flags=lanczos',str(frame)],check=True)
        subprocess.run(['cwebp','-quiet','-q','88','-m','5','-sharp_yuv',str(frame),'-o',str(still)],check=True)
        dest.replace(movie)
        still.replace(poster)


def prepare(languages):
    available = []
    local = SOURCE.is_dir() and (PROJECT/'ЗАДАНИЕ.md').is_file()
    cache = PROJECT / '.work/home-films'
    if local:
        cache.mkdir(exist_ok=True, parents=True)
    for lang in languages:
        filename = f'place-of-truth-15s-{lang}.mp4'
        movie, poster = DEST / filename, DEST / f'cover-{lang}.webp'
        source = SOURCE / filename
        if local and source.is_file():
            stamp = cache / (lang+'.sha256')
            fingerprint = digest(source)
            if (not movie.exists() or not poster.exists() or not stamp.exists()
                    or stamp.read_text().strip() != fingerprint):
                print('Encoding', filename, flush=True)
                encode(source, movie, poster, cache)
                stamp.write_text(fingerprint+'\n')
        if movie.is_file() and poster.is_file() and 0 < movie.stat().st_size < 4000000:
            available.append(lang)
    return available

