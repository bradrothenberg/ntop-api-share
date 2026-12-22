# /// script
# dependencies = ["pillow"]
# ///
"""Assemble frames written by camera_paths.frames_to() into a looping GIF.

    uv run --script make_gif.py <frames_dir> <out.gif> [--size 400] [--step 1]
                                [--colors 128] [--ms 60] [--prefix f]

--size   longest side in pixels (frames are scaled, aspect kept)
--step   keep every Nth frame; the frame time is multiplied to keep the speed
--colors one shared palette for all frames, so the image doesn't flicker

Run it outside nTop: nTop's console has no Pillow. Smaller and fewer-colour GIFs
play in more viewers; over ~5 MB, some show only the first frame.
"""
import argparse
import glob
import os

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("frames_dir")
ap.add_argument("out")
ap.add_argument("--size", type=int, default=400)
ap.add_argument("--step", type=int, default=1)
ap.add_argument("--colors", type=int, default=128)
ap.add_argument("--ms", type=int, default=60, help="milliseconds per source frame")
ap.add_argument("--prefix", default="f")
a = ap.parse_args()

paths = sorted(glob.glob(os.path.join(a.frames_dir, a.prefix + "*.png")))[::a.step]
if not paths:
    raise SystemExit("no %s*.png frames in %s" % (a.prefix, a.frames_dir))
frames = []
for p in paths:
    im = Image.open(p).convert("RGB")
    im.thumbnail((a.size, a.size), Image.LANCZOS)
    frames.append(im)
pal = frames[0].quantize(colors=a.colors, method=Image.Quantize.MEDIANCUT)
frames = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
frames[0].save(a.out, save_all=True, append_images=frames[1:],
               duration=a.ms * a.step, loop=0, optimize=True)
print("%s: %d frames, %d KB" % (a.out, len(frames), os.path.getsize(a.out) // 1024))
