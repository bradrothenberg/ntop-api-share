"""Contact sheet of an encoded film: one labelled thumbnail every N seconds.

The agent reads this image to review its own film, and a person can mark it up
with timestamps. Frames are taken from the encoded file, not from source frames,
so the sheet shows what a viewer will see.

    python contact_sheet.py film.mp4 sheet.jpg --every 4 --columns 6
    python contact_sheet.py film.mp4 sheet.jpg --times 0.5,12,33.5,60

Needs FFmpeg (on PATH or --ffmpeg) and Pillow.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def duration_seconds(ffmpeg, film):
    out = subprocess.run([ffmpeg, '-hide_banner', '-i', str(film)], capture_output=True, text=True).stderr
    m = re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)', out)
    if not m:
        sys.exit('could not read the duration of ' + str(film))
    h, mnt, s = m.groups()
    return int(h) * 3600 + int(mnt) * 60 + float(s)


def grab(ffmpeg, film, t, width, target):
    cmd = [ffmpeg, '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', str(film), '-frames:v', '1', '-vf', f'scale={width}:-2', str(target)]
    subprocess.run(cmd, check=True)
    return Image.open(target).convert('RGB')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('film')
    ap.add_argument('output')
    ap.add_argument('--every', type=float, default=5.0, help='seconds between thumbnails')
    ap.add_argument('--times', default='', help='comma separated seconds; replaces --every')
    ap.add_argument('--columns', type=int, default=6)
    ap.add_argument('--width', type=int, default=480, help='thumbnail width in pixels')
    ap.add_argument('--ffmpeg', default='ffmpeg')
    a = ap.parse_args()

    total = duration_seconds(a.ffmpeg, a.film)
    if a.times:
        times = [float(v) for v in a.times.split(',')]
    else:
        times = []
        t = a.every / 2
        while t < total:
            times.append(t)
            t += a.every
    try:
        font = ImageFont.truetype('consola.ttf', 16)
    except OSError:
        font = ImageFont.load_default()

    label_h = 26
    thumbs = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, t in enumerate(times):
            thumbs.append(grab(a.ffmpeg, a.film, t, a.width, Path(tmp) / f'{i:04d}.png').copy())
    th = thumbs[0].size[1]
    rows = -(-len(thumbs) // a.columns)
    sheet = Image.new('RGB', (a.columns * a.width, rows * (th + label_h)), (13, 12, 11))
    draw = ImageDraw.Draw(sheet)
    for i, (t, im) in enumerate(zip(times, thumbs)):
        x, y = (i % a.columns) * a.width, (i // a.columns) * (th + label_h)
        sheet.paste(im, (x, y))
        draw.text((x + 8, y + th + 4), f'{int(t // 60)}:{t % 60:05.2f}', fill=(200, 196, 191), font=font)
    sheet.save(a.output, quality=88)
    print(f'{len(thumbs)} frames from {total:.1f} s -> {a.output} {sheet.size[0]}x{sheet.size[1]}')


if __name__ == '__main__':
    main()
