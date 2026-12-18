"""Draws the sample character "Pip" (a small TV-head robot) with PIL: 5 poses x 3 mouths -> assets/sample_char/.
Everything here is drawn from code, so the pictures are as free to use as the code (MIT).
Run: python tools/make_sample_char.py"""
import json, math, os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "sample_char")
Z = 2                                   # drawn at 2x, then reduced (smooth edges)
CW, CH = 600, 800

BODY, BODY_D = (70, 168, 158), (50, 130, 122)
FRAME, FRAME_D = (232, 230, 222), (190, 188, 180)
SCREEN = (28, 38, 44)
FACE = (150, 255, 222)
ANT = (250, 196, 60)
LIMB = (58, 150, 140)


def capsule(d, a, b, w, col):
    d.line([a, b], fill=col, width=int(w))
    for p in (a, b):
        d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=col)


def draw(pose, mouth):
    im = Image.new("RGBA", (CW * Z, CH * Z), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    s = lambda *v: [x * Z for x in v]
    cx = 300
    # legs
    for dx in (-55, 55):
        capsule(d, s(cx + dx, 650), s(cx + dx, 735), 34 * Z, LIMB)
        d.rounded_rectangle(s(cx + dx - 36, 728, cx + dx + 36, 760), radius=14 * Z, fill=FRAME_D)
    # body
    d.rounded_rectangle(s(cx - 120, 450, cx + 120, 670), radius=60 * Z, fill=BODY)
    d.rounded_rectangle(s(cx - 120, 600, cx + 120, 670), radius=40 * Z, fill=BODY_D)
    d.rounded_rectangle(s(cx - 120, 450, cx + 120, 640), radius=60 * Z, fill=BODY)
    d.ellipse(s(cx - 26, 520, cx + 26, 572), fill=FRAME)                   # chest button
    d.ellipse(s(cx - 14, 532, cx + 14, 560), fill=ANT)
    # arms: (shoulder, elbow, hand) per side
    L, R = (cx - 112, 480), (cx + 112, 480)
    arms = {
        "idle": [(L, (cx - 160, 560), (cx - 150, 640)), (R, (cx + 160, 560), (cx + 150, 640))],
        "point": [(L, (cx - 160, 560), (cx - 150, 640)), (R, (cx + 195, 435), (cx + 255, 365))],
        "think": [(L, (cx - 160, 560), (cx - 150, 640)), (R, (cx + 175, 520), (cx + 95, 425))],
        "happy": [(L, (cx - 190, 400), (cx - 210, 300)), (R, (cx + 190, 400), (cx + 210, 300))],
        "surprised": [(L, (cx - 200, 470), (cx - 270, 430)), (R, (cx + 200, 470), (cx + 270, 430))],
    }[pose]
    for sh, el, ha in arms:
        capsule(d, s(*sh), s(*el), 30 * Z, LIMB); capsule(d, s(*el), s(*ha), 30 * Z, LIMB)
        d.ellipse(s(ha[0] - 24, ha[1] - 24, ha[0] + 24, ha[1] + 24), fill=FRAME)
    # neck + head (TV)
    d.rectangle(s(cx - 30, 420, cx + 30, 462), fill=FRAME_D)
    tilt = {"think": -5, "happy": 3, "surprised": 0}.get(pose, 0)
    head = Image.new("RGBA", (CW * Z, CH * Z), (0, 0, 0, 0)); h = ImageDraw.Draw(head)
    h.line(s(cx + 40, 160, cx + 85, 85), fill=FRAME_D, width=10 * Z)          # antenna
    h.ellipse(s(cx + 68, 62, cx + 106, 100), fill=ANT)
    h.rounded_rectangle(s(cx - 170, 150, cx + 170, 430), radius=70 * Z, fill=FRAME)
    h.rounded_rectangle(s(cx - 140, 178, cx + 140, 400), radius=50 * Z, fill=SCREEN)
    h.ellipse(s(cx - 186, 270, cx - 160, 310), fill=FRAME_D); h.ellipse(s(cx + 160, 270, cx + 186, 310), fill=FRAME_D)
    # eyes
    ey = 262
    for ex in (cx - 58, cx + 58):
        if pose == "happy":
            h.arc(s(ex - 28, ey - 18, ex + 28, ey + 30), 200, 340, fill=FACE, width=10 * Z)
        elif pose == "surprised":
            h.ellipse(s(ex - 30, ey - 30, ex + 30, ey + 30), outline=FACE, width=9 * Z)
            h.ellipse(s(ex - 9, ey - 9, ex + 9, ey + 9), fill=FACE)
        elif pose == "think":
            h.rounded_rectangle(s(ex - 24, ey - 14, ex + 24, ey - 2), radius=6 * Z, fill=FACE)   # looking up, squinting
        else:
            h.rounded_rectangle(s(ex - 18, ey - 30, ex + 18, ey + 30), radius=18 * Z, fill=FACE)
    # cheeks
    for ex in (cx - 100, cx + 100):
        h.ellipse(s(ex - 16, 318, ex + 16, 334), fill=(90, 150, 140))
    # mouth: 0 closed, 1 half, 2 open
    my = 340
    if mouth == 0:
        if pose in ("happy", "idle", "point"):
            h.arc(s(cx - 34, my - 30, cx + 34, my + 14), 20, 160, fill=FACE, width=8 * Z)
        else:
            h.rounded_rectangle(s(cx - 24, my - 4, cx + 24, my + 6), radius=5 * Z, fill=FACE)
    elif mouth == 1:
        h.ellipse(s(cx - 26, my - 14, cx + 26, my + 16), fill=FACE)
        h.ellipse(s(cx - 16, my - 6, cx + 16, my + 9), fill=SCREEN)
    else:
        h.rounded_rectangle(s(cx - 34, my - 24, cx + 34, my + 30), radius=26 * Z, fill=FACE)
        h.rounded_rectangle(s(cx - 22, my - 13, cx + 22, my + 20), radius=18 * Z, fill=SCREEN)
    if tilt:
        head = head.rotate(tilt, resample=Image.BICUBIC, center=(cx * Z, 440 * Z))
    im.alpha_composite(head)
    return im.resize((CW, CH), Image.LANCZOS)


def main():
    os.makedirs(OUT, exist_ok=True)
    poses = ["idle", "point", "think", "happy", "surprised"]
    for p in poses:
        for m in range(3):
            draw(p, m).save(os.path.join(OUT, "%s_%d.png" % (p, m)))
    cfg = {
        "name": "Pip",
        "voice": {"engine": "edge", "name": "ko-KR-InJoonNeural", "rate": "+12%", "pitch": "+0Hz"},
        "cycle": ["idle", "point"],
        "thinking": "think",
        "keywords": {"happy": ["안녕", "축하", "완성", "좋아", "hello", "yay"],
                     "surprised": ["?!", "진짜", "헉", "wow"],
                     "think": ["음…", "글쎄", "hmm"]},
    }
    json.dump(cfg, open(os.path.join(OUT, "character.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    sheet = Image.new("RGBA", (CW * len(poses) // 2, CH // 2), (14, 14, 14, 255))   # contact sheet for the README
    for k, p in enumerate(poses):
        sheet.alpha_composite(draw(p, 2 if p == "happy" else 0).resize((CW // 2, CH // 2), Image.LANCZOS), (k * CW // 2, 0))
    os.makedirs(os.path.join(OUT, "..", "..", "docs"), exist_ok=True)
    sheet.convert("RGB").save(os.path.join(OUT, "..", "..", "docs", "sample_char_poses.png"))
    print("wrote", os.path.abspath(OUT))


if __name__ == "__main__":
    main()
