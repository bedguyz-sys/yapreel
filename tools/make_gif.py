"""MP4 -> small looping GIF for the README.
python tools/make_gif.py examples/hello.mp4 docs/demo_shorts.gif --width 300 --fps 10 [--start 0 --seconds 14]"""
import argparse
import cv2
from PIL import Image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--width", type=int, default=480); ap.add_argument("--fps", type=float, default=10)
    ap.add_argument("--start", type=float, default=0); ap.add_argument("--seconds", type=float, default=0)
    ap.add_argument("--colors", type=int, default=96)
    a = ap.parse_args()
    c = cv2.VideoCapture(a.src); vfps = c.get(cv2.CAP_PROP_FPS); n = int(c.get(cv2.CAP_PROP_FRAME_COUNT))
    end = n if not a.seconds else min(n, int((a.start + a.seconds) * vfps))
    frames, t = [], a.start
    while int(t * vfps) < end:
        c.set(cv2.CAP_PROP_POS_FRAMES, int(t * vfps)); ok, fr = c.read()
        if not ok: break
        im = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
        frames.append(im.resize((a.width, int(im.height * a.width / im.width)), Image.LANCZOS))
        t += 1 / a.fps
    # one palette for every frame (no colour flicker): built from a strip of sample frames
    strip = Image.new("RGB", (frames[0].width * 6, frames[0].height))
    for k in range(6):
        strip.paste(frames[k * (len(frames) - 1) // 5], (k * frames[0].width, 0))
    pal = strip.quantize(a.colors, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(a.dst, save_all=True, append_images=q[1:], duration=int(1000 / a.fps), loop=0, optimize=True)
    print(a.dst, len(q), "frames")


if __name__ == "__main__":
    main()
