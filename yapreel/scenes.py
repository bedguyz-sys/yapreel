"""Scene painters: one slide type per function. Each returns a Painter whose draw(im, d, cx) paints the slide
(redrawn while its items animate, then cached) and sprites(cx) -> [(RGBA, x, y)] pictures drawn every frame.
All coordinates are on the 1920x1080 stage."""
import functools, math, re
from PIL import Image, ImageDraw, ImageFilter
from .config import W, H, BG, WHITE, RED, GRAY, DIM, CARD, WIN
from .fonts import F


# ---------------------------------------------------------------- animation helpers

def clamp(x): return 0.0 if x < 0 else 1.0 if x > 1 else x
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def mix(c, a, base=None):
    base = BG if base is None else base
    return tuple(int(base[j] + (c[j] - base[j]) * a) for j in range(3))
def wave_(t, sp=1.0, ph=0.0): return math.sin(2 * math.pi * sp * t + ph)


class Cx:
    """state of one frame inside a scene: k = sentence index, t = seconds since the scene began, S = sentence starts."""
    def __init__(self, k, t, S, dur):
        self.k, self.t, self.S, self.n, self.dur = k, t, S, len(S), dur

    def since(self, s):                              # seconds since sentence s began (negative before it)
        return self.t - self.S[min(s, self.n - 1)]

    def A(self, i, total, at=None, delay=0.12, step=0.22, length=0.45):
        """appear-progress 0..1 of item i of `total`; at[i] = sentence that reveals it (default: spread evenly)."""
        at = at or [min(self.n - 1, j * self.n // total) for j in range(total)]
        s = at[i]
        if self.k < s:
            return 0.0
        nth = [j for j in range(total) if at[j] == s].index(i)
        return ease((self.since(s) - delay - step * nth) / length)

# ---------------------------------------------------------------- drawn pictures (RGBA, drawn at 2x then reduced)

def _pic(s, draw):
    im = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), s * 2)
    return im.resize((s, s), Image.LANCZOS)



@functools.lru_cache(maxsize=None)
def pic(name, s=240, label=""):
    def file_(d, z):
        d.rounded_rectangle([z * .18, z * .06, z * .82, z * .94], radius=z * .06, fill=(235, 235, 235))
        d.polygon([(z * .62, z * .06), (z * .82, z * .26), (z * .62, z * .26)], fill=(190, 190, 190))
        col = {"EXE": RED, "DLL": (70, 120, 220), "JS": (230, 190, 40), "APK": (70, 170, 90)}.get(label, RED)
        d.rectangle([z * .10, z * .52, z * .72, z * .74], fill=col)
        d.text((z * .41, z * .63), label, font=F(int(z * .14), True), fill=WHITE, anchor="mm")
        for k in range(3):
            d.rectangle([z * .28, z * (.82 + k * .0), z * .70, z * .845], fill=(200, 200, 200))
    def gear(d, z):
        c, r1, r2, n = z / 2, z * .44, z * .34, 10
        pts = []
        for i in range(n * 4):
            a = 2 * math.pi * i / (n * 4); r = r1 if (i % 4) in (1, 2) else r2
            pts.append((c + r * math.cos(a), c + r * math.sin(a)))
        d.polygon(pts, fill=label and RED or (150, 150, 150))
        d.ellipse([c - z * .13, c - z * .13, c + z * .13, c + z * .13], fill=(0, 0, 0, 0))
    def refresh(d, z):
        c, r, w = z / 2, z * .34, int(z * .09)
        d.arc([c - r, c - r, c + r, c + r], 200, 340, fill=RED, width=w)
        d.arc([c - r, c - r, c + r, c + r], 20, 160, fill=WHITE, width=w)
        for ang, col in ((340, RED), (160, WHITE)):
            a = math.radians(ang); x, y = c + r * math.cos(a), c + r * math.sin(a)
            tx, ty = -math.sin(a), math.cos(a)
            d.polygon([(x + tx * z * .13, y + ty * z * .13), (x - ty * z * .1, y + tx * z * .1), (x + ty * z * .1, y - tx * z * .1)], fill=col)
    def shield(d, z):
        pts = [(z * .5, z * .06), (z * .86, z * .2), (z * .82, z * .56), (z * .5, z * .94), (z * .18, z * .56), (z * .14, z * .2)]
        d.polygon(pts, fill=RED)
        d.rounded_rectangle([z * .455, z * .26, z * .545, z * .62], radius=z * .04, fill=WHITE)
        d.ellipse([z * .45, z * .69, z * .55, z * .79], fill=WHITE)
    def box(d, z):
        d.polygon([(z * .5, z * .12), (z * .9, z * .3), (z * .5, z * .48), (z * .1, z * .3)], fill=(120, 120, 120))
        d.polygon([(z * .1, z * .3), (z * .5, z * .48), (z * .5, z * .9), (z * .1, z * .72)], fill=(80, 80, 80))
        d.polygon([(z * .9, z * .3), (z * .5, z * .48), (z * .5, z * .9), (z * .9, z * .72)], fill=(55, 55, 55))
        d.polygon([(z * .28, z * .21), (z * .34, z * .18), (z * .74, z * .36), (z * .68, z * .39)], fill=RED)
        d.text((z * .7, z * .64), label, font=F(int(z * .1), True), fill=WHITE, anchor="mm")
    def window(d, z):
        d.rounded_rectangle([z * .06, z * .16, z * .94, z * .84], radius=z * .04, fill=(235, 235, 235))
        d.rectangle([z * .06, z * .16, z * .94, z * .27], fill=(60, 60, 60))
        d.text((z * .86, z * .215), "✕", font=F(int(z * .06), True), fill=WHITE, anchor="mm")
        d.rectangle([z * .12, z * .34, z * .4, z * .76], fill=(200, 200, 200))
        for k in range(4):
            d.rectangle([z * .46, z * (.36 + k * .1), z * .88, z * (.40 + k * .1)], fill=(170, 170, 170) if k else RED)
    def magnifier(d, z):
        c, r, w = z * .4, z * .26, int(z * .08)
        d.line([c + r * .7, c + r * .7, z * .9, z * .9], fill=RED, width=int(z * .12))
        d.ellipse([c - r, c - r, c + r, c + r], outline=WHITE, width=w, fill=(255, 255, 255, 40))
    def hexdoc(d, z):
        d.rounded_rectangle([z * .02, z * .2, z * .98, z * .8], radius=z * .04, fill=(30, 30, 30), outline=(70, 70, 70), width=4)
        rows = ["4D 5A 90 00 03 00", "50 45 00 00 4C 01", "2E 74 65 78 74 00", "FF 25 00 20 40 00", "6D 73 63 6F 72 65"]
        for k, r in enumerate(rows):
            d.text((z * .07, z * (.27 + k * .1)), r, font=F(int(z * .075), False, True), fill=RED if k == 0 else (130, 130, 130))
    def bubble(d, z):
        d.rounded_rectangle([z * .08, z * .16, z * .92, z * .7], radius=z * .14, fill=RED)
        d.polygon([(z * .26, z * .66), (z * .44, z * .66), (z * .22, z * .88)], fill=RED)
        for k in range(3):
            d.ellipse([z * (.3 + k * .16), z * .4, z * (.38 + k * .16), z * .48], fill=WHITE)
    def download(d, z):
        d.rectangle([z * .4, z * .1, z * .6, z * .5], fill=WHITE)
        d.polygon([(z * .24, z * .46), (z * .76, z * .46), (z * .5, z * .72)], fill=WHITE)
        d.line([(z * .14, z * .66), (z * .14, z * .88), (z * .86, z * .88), (z * .86, z * .66)], fill=RED, width=int(z * .07), joint="curve")
    def norun(d, z):
        d.ellipse([z * .08, z * .08, z * .92, z * .92], outline=RED, width=int(z * .08))
        d.polygon([(z * .4, z * .3), (z * .4, z * .7), (z * .7, z * .5)], fill=WHITE)
        d.line([(z * .22, z * .78), (z * .78, z * .22)], fill=RED, width=int(z * .08))
    def dot(d, z):
        d.ellipse([0, 0, z - 1, z - 1], fill=RED)
    def cursor(d, z):
        d.rectangle([z * .3, 0, z * .7, z - 1], fill=WHITE)
    f = {"file": file_, "gear": gear, "refresh": refresh, "shield": shield, "box": box, "window": window, "magnifier": magnifier,
         "hexdoc": hexdoc, "bubble": bubble, "download": download, "norun": norun, "dot": dot, "cursor": cursor}[name]
    return _pic(s, f)

def rot(img, deg): return img.rotate(deg, resample=Image.BICUBIC)
def scaled(img, k):
    s = max(1, int(img.width * k)); return img.resize((s, s), Image.BICUBIC)


# ---------------------------------------------------------------- scene painters
# A painter has draw(im, d, cx) (redrawn while items animate, then cached) and sprites(cx) -> [(RGBA, cx, cy)] every frame.

class Painter:
    zoom, mark = 0.035, True
    def __init__(self, draw, sprites=None, zoom=None):
        self.draw, self.sprites = draw, sprites or (lambda cx: [])
        if zoom is not None:
            self.zoom = zoom



def header(d, cx, tag, title):
    """quiet header: small accent-coloured tag (e.g. "STEP 1"), a short rule, then the title (no filled boxes)"""
    a = ease(cx.t / 0.6); off = int((1 - a) * 24)
    d.text((140, 82), tag, font=F(28, True), fill=mix(RED, a), anchor="ls")
    d.rectangle([140, 98, 140 + int(56 * a), 102], fill=RED)
    d.text((140, 214 + off), title, font=F(62, True), fill=mix(WHITE, a), anchor="ls")


def s_image(path):
    src = Image.open(path).convert("RGB"); src = src.resize((W, int(src.height * W / src.width)), Image.LANCZOS)
    def draw(im, d, cx):
        im.paste(src, (0, (H - src.height) // 2))
    p = Painter(draw, zoom=0.09); p.center = False; p.logo_plate = True; return p   # a busy picture: the corner logo gets a dark plate


def s_big(lines, sub=None, art=None, y0=None):
    """Large centred words; lines = [[(text, colour), ...], ...]; each line rises in on its own."""
    def draw(im, d, cx):
        f = F(110, True)
        top = y0 if y0 is not None else (330 if art else 400) - (len(lines) - 1) * 75
        for k, spans in enumerate(lines):
            a = ease((cx.t - 0.15 - 0.3 * k) / 0.5)
            if a <= 0: continue
            total = sum(d.textlength(t, font=f) for t, _ in spans)
            x = (W - total) / 2; y = top + k * 150 + int((1 - a) * 50)
            for t, c in spans:
                d.text((x, y), t, font=f, fill=mix(c, a), anchor="ls"); x += d.textlength(t, font=f)
        if sub:
            a = ease((cx.t - 0.3 - 0.3 * len(lines)) / 0.5)
            d.text((W / 2, top + len(lines) * 150 - 20), sub, font=F(44), fill=mix(GRAY, a), anchor="ms")
    if art:   # put the picture in the middle of the gap between the words and the subtitle
        top = y0 if y0 is not None else 330 - (len(lines) - 1) * 75
        text_bot = top + len(lines) * 150 - 20 + (20 if sub else -90)
        target = (text_bot + 930) / 2; shift = {}
        def placed(cx, art=art):
            sp = art(cx)
            if "d" not in shift and sp: shift["d"] = target - sp[0][2]
            return [(q, x, y + shift.get("d", 0)) for q, x, y in sp]
        p = Painter(draw, placed)
    else:
        p = Painter(draw)
    p.center = False; return p


def s_bullets(tag, title, items, hi=None, at=None, check=False, art=None, step=None):
    """items: list of (main, detail); hi = index drawn in red; check = tick boxes instead of dots."""
    def draw(im, d, cx):
        header(d, cx, tag, title)
        y = 300
        for i, (main, det) in enumerate(items):
            a = cx.A(i, len(items), at)
            if a > 0:
                x = 160 + int((1 - a) * 80)
                c = RED if hi is not None and i == hi else WHITE
                if check:
                    d.rounded_rectangle([x - 62, y - 40, x - 18, y + 4], radius=8, outline=mix(GRAY, a), width=4)
                    p = clamp((a - 0.5) * 2)
                    if p > 0:
                        pts = [(x - 54, y - 18), (x - 44, y - 6), (x - 22, y - 36)]
                        d.line(pts[:2] if p < .4 else pts, fill=RED, width=8, joint="curve")
                else:
                    d.ellipse([x - 50, y - 14, x - 32, y + 4], fill=mix(RED, a))
                d.text((x, y), main, font=F(56, True), fill=mix(c, a), anchor="ls")
                if det:
                    d.text((x, y + 58), det, font=F(38), fill=mix(GRAY, a), anchor="ls")
            y += (step or 140) if det else 100
    return Painter(draw, art)


def s_flow(tag, title, boxes, caption=None):
    n = len(boxes); bh, gap = 170, 64
    # each box as wide as its text needs (min 300), so long names never spill onto the arrows
    ws = [max(300, int(max(F(48, True).getlength(nm), F(30).getlength(dt)) + 56)) for nm, dt, _ in boxes]
    xs = [(W - (sum(ws) + (n - 1) * gap)) / 2]
    for w_ in ws[:-1]: xs.append(xs[-1] + w_ + gap)
    y = 380
    at = ([0, 0, 1, 1] + [1] * n)[:n]
    def draw(im, d, cx):
        header(d, cx, tag, title)
        for i, (name, det, col) in enumerate(boxes):
            a = cx.A(i, n, at)
            if a <= 0: continue
            x, bw = xs[i], ws[i]; yy = y + int((1 - a) * 60)
            d.rounded_rectangle([x, yy, x + bw, yy + bh], radius=22, fill=mix(col if col else CARD, a))
            d.text((x + bw / 2, yy + 72), name, font=F(48, True), fill=mix(WHITE, a), anchor="mm")
            d.text((x + bw / 2, yy + 128), det, font=F(30), fill=mix((225, 225, 225), a), anchor="mm")
            if i < n - 1 and cx.A(i + 1, n, at) > 0:
                ax = x + bw + 14
                d.line([ax, y + bh / 2, ax + gap - 34, y + bh / 2], fill=GRAY, width=6)
                d.polygon([(ax + gap - 28, y + bh / 2), (ax + gap - 46, y + bh / 2 - 14), (ax + gap - 46, y + bh / 2 + 14)], fill=GRAY)
        if caption and cx.k >= cx.n - 1:
            a = ease((cx.since(cx.n - 1) - 0.2) / 0.5)
            d.text((W / 2, y + bh + 120), caption, font=F(40), fill=mix(GRAY, a), anchor="ms")
    def sprites(cx):
        if cx.k < 1 or cx.since(1) < 0.8: return []
        p = (cx.t * 0.45) % 1.0                         # a request dot runs along the chain and back
        xs_ = xs[0] + ws[0] / 2; span = xs[-1] + ws[-1] / 2 - xs_
        x = xs_ + span * (p * 2 if p < .5 else 2 - p * 2)
        return [(pic("dot", 34), x, y - 40)]
    return Painter(draw, sprites)


PS_BLUE, PS_TEXT = (1, 36, 86), (238, 237, 240)


def s_terminal(tag, title, lines, note=None, at=None, art=None, window_title="Terminal", prompt="$ "):
    """A terminal window. lines: (text, colour); a line starting with '> ' is typed after the prompt."""
    x0, y0, x1 = 160, 260, W - 160
    y1 = y0 + 50 + 50 + len(lines) * 64
    fp, fc = F(38, True, True), F(32)               # output lines use the text font (Korean comments)
    at = at or [0] * len(lines)
    def typed(cx, i, t):
        if cx.k < at[i]: return ""
        p = clamp((cx.since(at[i]) - 0.3 - 0.9 * [j for j in range(len(lines)) if at[j] == at[i]].index(i)) / 0.8)
        return t[:int(round(len(t) * p))]
    def draw(im, d, cx):
        header(d, cx, tag, title)
        d.rectangle([x0, y0, x1, y1], fill=PS_BLUE, outline=(90, 90, 90), width=2)
        d.rectangle([x0, y0, x1, y0 + 50], fill=(255, 255, 255))
        d.rectangle([x0 + 18, y0 + 13, x0 + 42, y0 + 37], fill=PS_BLUE)
        d.text((x0 + 30, y0 + 25), ">", font=F(20, True, True), fill=WHITE, anchor="mm")
        d.text((x0 + 58, y0 + 25), window_title, font=F(24), fill=(20, 20, 20), anchor="lm")
        cy = y0 + 25                                     # minimise, maximise, close
        d.line([x1 - 170, cy, x1 - 150, cy], fill=(40, 40, 40), width=2)
        d.rectangle([x1 - 104, cy - 10, x1 - 84, cy + 10], outline=(40, 40, 40), width=2)
        d.line([x1 - 38, cy - 10, x1 - 18, cy + 10], fill=(40, 40, 40), width=2); d.line([x1 - 38, cy + 10, x1 - 18, cy - 10], fill=(40, 40, 40), width=2)
        y = y0 + 100
        for i, (t, c) in enumerate(lines):
            if t.startswith("> "):
                if cx.k >= at[i]:
                    d.text((x0 + 30, y), prompt, font=fp, fill=PS_TEXT, anchor="lm")
                    d.text((x0 + 30 + d.textlength(prompt, font=fp), y), typed(cx, i, t[2:]), font=fp, fill=(255, 255, 120) if c == WHITE else c, anchor="lm")
            elif cx.k >= at[i] and (i == 0 or not lines[i - 1][0].startswith("> ")
                                    or typed(cx, i - 1, lines[i - 1][0][2:]) == lines[i - 1][0][2:]):   # after its command is typed
                d.text((x0 + 30, y), t, font=fc, fill=(150, 175, 210) if c == DIM else c, anchor="lm")
            y += 64
        if note and cx.k >= cx.n - 2:
            a = ease((cx.since(max(0, cx.n - 2)) - 0.2) / 0.5)
            d.text((W / 2, y1 + 90), note, font=F(40), fill=mix(GRAY, a), anchor="ms")
    def sprites(cx):
        out = []
        cmd = [i for i, (t, _) in enumerate(lines) if t.startswith("> ") and cx.k >= at[i]]
        if cmd:                                          # blinking cursor after the last typed command
            i = cmd[-1]; s = typed(cx, i, lines[i][0][2:])
            if int(cx.t * 2.2) % 2 == 0 or len(s) < len(lines[i][0]) - 2:
                x = x0 + 30 + fp.getlength(prompt + s) + 12
                out.append((pic("cursor", 36), x, y0 + 100 + 64 * i))
        return out + (art(cx) if art else [])
    return Painter(draw, sprites)


def s_chat(tag, title, user, answer=None, at_user=0, at_answer=2, art=None, until=None, bot_name="AI"):
    """A chat: the user's message (grey bubble from the top-right corner), then the answer card named bot_name
    (thinking dots, then typed out). until = sentence index where the user's bubble goes away."""

    fu = F(44); LH = 62
    ul = user.split("\n"); uh = 64 + len(ul) * LH
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    # the user's message comes from the top-right corner (where the logo / interjections live): bubble sized to the
    # words with a short tail; drops below the title only when it is too wide to sit beside it
    bx1 = W - 140; bx0 = bx1 - int(max(probe.textlength(l, font=fu) for l in ul) + 80)
    by = 150 if bx0 > 140 + probe.textlength(title, font=F(62, True)) + 60 else 260
    def draw(im, d, cx):
        header(d, cx, tag, title)
        if cx.k < at_user or (until is not None and cx.k >= until): return
        a = ease((cx.since(at_user) - 0.1) / 0.4); c = mix((62, 62, 62), a)
        d.rounded_rectangle([bx0, by, bx1, by + uh], radius=26, fill=c)
        d.polygon([(bx1 - 150, by + 2), (bx1 - 90, by + 2), (bx1 - 100, 124)], fill=c)   # tail up to the logo
        n = int(len(user) * clamp((cx.since(at_user) - 0.3) / 1.3)); shown = user[:n].split("\n")
        for k, l in enumerate(shown):
            d.text((bx0 + 40, by + 36 + k * LH), l, font=fu, fill=WHITE, anchor="la")
        if answer and cx.k >= at_answer:
            al = answer.split("\n"); ay = max(by + uh, 300) + 70; s = cx.since(at_answer)
            a = ease(s / 0.35)
            d.rounded_rectangle([150, ay, 150 + 1400, ay + 64 + len(al) * LH], radius=26, fill=mix(CARD, a), outline=mix(RED, a), width=3)
            d.text((150, ay - 14), bot_name, font=F(32, True), fill=mix(RED, a), anchor="ld")
            if s < 0.9:                                  # "thinking" dots, then the answer types out
                for j in range(3):
                    d.ellipse([190 + j * 34, ay + 50, 210 + j * 34, ay + 70], fill=WHITE if int(s * 8) % 3 == j else (90, 90, 90))
            else:
                n = int(len(answer) * clamp((s - 0.9) / 0.9))
                for k, l in enumerate(answer[:n].split("\n")):
                    d.text((194, ay + 34 + k * LH), l, font=fu, fill=WHITE, anchor="la")
    p = Painter(draw, art); p.center = False
    p.interject_y = lambda k: by + uh + 16 if k >= at_user and (until is None or k < until) else None   # an interjection while the chat bubble is up goes right under it
    return p


def s_cards(tag, title, cards, at=None, icons=()):
    n = len(cards); cw, ch, gap = 500, 380, 60
    x0 = (W - (n * cw + (n - 1) * gap)) / 2
    def draw(im, d, cx):
        header(d, cx, tag, title)
        for i, (num, name, det) in enumerate(cards):
            a = cx.A(i, n, at)
            if a <= 0: continue
            x = x0 + i * (cw + gap); y = 290 + int((1 - a) * 80)
            d.rounded_rectangle([x, y, x + cw, y + ch], radius=24, fill=mix(CARD, a))
            d.text((x + 40, y + 70), num, font=F(44, True), fill=mix(RED, a), anchor="ls")
            d.text((x + 40, y + 165), name, font=F(56, True), fill=mix(WHITE, a), anchor="ls")
            for k, l in enumerate(det.split("\n")):
                d.text((x + 40, y + 240 + k * 54), l, font=F(40), fill=mix(GRAY, a), anchor="ls")
    def sprites(cx):
        out = []
        for i, ic in enumerate(icons):
            a = cx.A(i, n, at)
            if a >= 1:
                out.append((ic, x0 + i * (cw + gap) + cw - 80, 345 + 6 * wave_(cx.t, 0.7, i)))
        return out
    return Painter(draw, sprites)


def s_bars(tag, title, rows, total_label, at=None, hi=None, span=1000):
    """hi = row drawn in red (default: the largest); span = pixels of the longest bar."""
    mx = max(v for _, v, _ in rows)
    dd = ImageDraw.Draw(Image.new("RGB", (8, 8)))   # long names push the bars right
    x0 = max(700, 150 + int(max(dd.textlength(n, font=F(42)) for n, _, _ in rows)) + 50)
    span = min(span, W - 150 - x0 - int(max(dd.textlength(l, font=F(40, True)) for _, _, l in rows)) - 24)
    def draw(im, d, cx):
        header(d, cx, tag, title)
        y = 330
        for i, (name, v, lab) in enumerate(rows):
            a = cx.A(i, len(rows), at, length=1.0)
            if a > 0:
                d.text((150, y), name, font=F(42), fill=mix(WHITE, clamp(a * 3)), anchor="ls")
                bw = max(24, int(span * v / mx * a))
                d.rounded_rectangle([x0, y - 32, x0 + span, y - 4], radius=14, fill=(30, 30, 30))
                d.rounded_rectangle([x0, y - 32, x0 + bw, y - 4], radius=14, fill=RED if ((i in hi if isinstance(hi, (tuple, list)) else i == hi) if hi is not None else v == mx) else (150, 150, 150))
                d.text((x0 + bw + 24, y - 2), lab, font=F(40, True), fill=mix(WHITE, a), anchor="ls")
            y += 120
        if cx.k >= cx.n - 1:
            a = ease((cx.since(cx.n - 1) - 0.2) / 0.5)
            d.text((150, y + 40), total_label, font=F(38), fill=mix(GRAY, a), anchor="ls")
    return Painter(draw)


def s_facts(tag, title, rows, foot=None, at=None, art=None):
    """rows of (key, value); a value starting with a number counts up as it appears."""
    kx = 150 + max(F(44).getlength(k) for k, _ in rows) + 70
    vf = 52                                              # shrink values that would run into the picture on the right
    while vf > 38 and kx + max(F(vf, True).getlength(v) for _, v in rows) > (1400 if art else 1760): vf -= 2
    def draw(im, d, cx):
        header(d, cx, tag, title)
        y = 320
        for i, (k, v) in enumerate(rows):
            a = cx.A(i, len(rows), at)
            if a > 0:
                m = re.match(r"^(\d+)(.*)$", v)
                shown = (str(int(round(int(m.group(1)) * a))) + m.group(2)) if m else v
                x = int((1 - a) * 80)
                d.text((150 + x, y), k, font=F(44), fill=mix(GRAY, a), anchor="ls")
                d.text((kx + x, y), shown, font=F(vf, True), fill=mix(WHITE, a), anchor="ls")
                d.rectangle([150, y + 30, 1500, y + 31], fill=mix((40, 40, 40), a))
            y += 112
        if foot and cx.k >= cx.n - 1:
            a = ease((cx.since(cx.n - 1) - 0.2) / 0.5)
            d.text((150, y + 40), foot, font=F(38), fill=mix(GRAY, a), anchor="ls")
    return Painter(draw, art)


# ---------------------------------------------------------------- sprite sets (pictures that keep moving)

def a_scan(cx):
    return [(pic("hexdoc", 520), W / 2, 740), (pic("magnifier", 230), W / 2 + 170 * wave_(cx.t, 0.35), 730 + 40 * wave_(cx.t, 0.7))]
def a_files(cx):
    labels = ["EXE", "DLL", "JS", "APK"]
    return [(pic("file", 200, l), 1450 + (j % 2) * 230, 430 + (j // 2) * 250 + 14 * wave_(cx.t, 0.6, j * 1.3)) for j, l in enumerate(labels)]
def a_shield(cx): return [(scaled(pic("shield", 230), 1 + 0.05 * wave_(cx.t, 1.0)), W / 2, 715)]
def a_download(cx): return [(pic("download", 200), W / 2, 760 - 26 * abs(wave_(cx.t, 0.9)))]
def a_gears(cx):
    return [(rot(pic("gear", 260, "r"), cx.t * 40), 1560, 470), (rot(pic("gear", 190), -cx.t * 55 + 18), 1745, 640)]
def a_refresh(cx): return [(rot(pic("refresh", 200), -cx.t * 90), 1660, 790)]
def a_bubble(cx): return [(pic("bubble", 200), 1660, 770 + 12 * wave_(cx.t, 0.7))]
def a_scan_small(cx):
    return [(pic("hexdoc", 300), 1640, 800), (pic("magnifier", 150), 1640 + 90 * wave_(cx.t, 0.4), 790 + 25 * wave_(cx.t, 0.8))]
def a_window(cx): return [(pic("window", 300), 1600, 560 + 14 * wave_(cx.t, 0.6))]
def a_norun(cx): return [(scaled(pic("norun", 260), 1 + 0.04 * wave_(cx.t, 0.9)), 1600, 520)]

# ---------------------------------------------------------------- real screenshots and a 3D solid

def s_shot(tag, title, path, notes=(), at=None, art=None, shot_h=700):
    """A real program window (PNG) on the left, slid in with a shadow-free frame; notes appear on the right."""
    shot = _fit_shot(path, shot_h)
    sx = 110 if notes else (W - shot.width) // 2
    def draw(im, d, cx):
        header(d, cx, tag, title)
        a = ease((cx.t - 0.1) / 0.6)
        if a > 0:
            x = sx + int((1 - a) * -120)
            im.paste(shot, (x, 250), shot)
        x0 = sx + shot.width + 70; y = 340
        for i, t in enumerate(notes):
            b = cx.A(i, len(notes), at)
            if b > 0:
                d.ellipse([x0, y - 30, x0 + 18, y - 12], fill=mix(RED, b))
                for j, l in enumerate(t.split("\n")):
                    d.text((x0 + 40 + int((1 - b) * 60), y + j * 52), l, font=F(42 if j == 0 else 34, j == 0), fill=mix(WHITE if j == 0 else GRAY, b), anchor="ls")
            y += 70 + 52 * t.count("\n") + 40
    return Painter(draw, art)


def _fit_shot(path, shot_h, r=16):
    """screenshot scaled to shot_h, corners rounded (RGBA, 2 px grey edge)."""
    src = Image.open(path).convert("RGB")
    k = shot_h / src.height
    sh = src.resize((int(src.width * k), shot_h), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (sh.width * 2, shot_h * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, sh.width * 2 - 1, shot_h * 2 - 1], radius=r * 2, fill=255)
    sh.putalpha(m.resize(sh.size, Image.LANCZOS))
    edge = Image.new("RGBA", sh.size, (0, 0, 0, 0))
    ImageDraw.Draw(edge).rounded_rectangle([0, 0, sh.width - 1, shot_h - 1], radius=r, outline=(80, 80, 80, 255), width=2)
    sh.alpha_composite(edge)
    return sh


def s_gallery(tag, title, items, at=None, shot_h=610, y0=250):
    """Real screenshots shown one after another: items = [(png, caption)]; at[i] = sentence that brings item i
    (default: one per sentence). The new shot slides in from the right over the old one; caption under the title."""
    shots = [_fit_shot(pth, shot_h) for pth, _ in items]
    at = at or list(range(len(items)))
    def cur(cx):
        i = 0
        for j, s in enumerate(at):
            if cx.k >= s: i = j
        return i
    def draw(im, d, cx):
        header(d, cx, tag, title)
        i = cur(cx)
        a = ease((cx.since(at[i]) - 0.05) / 0.55) if at[i] > 0 or i > 0 else ease((cx.t - 0.1) / 0.6)
        if i > 0 and a < 1:
            o = shots[i - 1]; ox = (W - o.width) // 2
            im.paste(o, (ox, y0), o)
        sh = shots[i]; x = (W - sh.width) // 2 + int((1 - a) * (W - (W - sh.width) // 2))
        if a > 0:
            im.paste(sh, (x, y0), sh)
        cap = items[i][1]
        if cap:
            b = ease((cx.since(at[i]) - 0.3) / 0.5) if at[i] > 0 or i > 0 else ease((cx.t - 0.4) / 0.5)
            tw = d.textlength(cap, font=F(36, True))
            cx0 = W - 110 - tw
            d.rounded_rectangle([cx0 - 22, 168, W - 88, 222], radius=12, fill=mix(RED, b))
            d.text((cx0, 208), cap, font=F(36, True), fill=mix(WHITE, b), anchor="ls")
        # small dots: which shot of how many
        for j in range(len(items)):
            cxd = W // 2 + (j - (len(items) - 1) / 2) * 34
            d.ellipse([cxd - 7, y0 + shot_h + 18, cxd + 7, y0 + shot_h + 32], fill=RED if j == i else (90, 90, 90))
    p = Painter(draw); p.interject_y = lambda k: 236   # interjections go under the caption tag
    return p


def s_zoom(tag, title, path, steps, at=None, box_h=600, y0=250):
    """One real screenshot, zoomed part by part. steps = [(rect, label)], rect = (x0, y0, x1, y1) in
    source pixels or None for the whole picture; at[i] = sentence that moves the view to step i (default i).
    The view glides from the previous part to the next one (1.1 s); on the right a small map of the whole picture
    marks the part in red, with the label under it."""
    src = Image.open(path).convert("RGB")
    bw = int(box_h * 16 / 9)
    k = src.width / src.height
    # pad the source to 16:9 so "whole picture" fits the box exactly
    if k > 16 / 9:
        ph = int(src.width * 9 / 16); pad = Image.new("RGB", (src.width, ph), BG); pad.paste(src, (0, (ph - src.height) // 2)); oy, ox = (ph - src.height) // 2, 0
    else:
        pw = int(src.height * 16 / 9); pad = Image.new("RGB", (pw, src.height), BG); pad.paste(src, ((pw - src.width) // 2, 0)); ox, oy = (pw - src.width) // 2, 0
    PW, PH = pad.size
    full = (0.0, 0.0, float(PW), float(PH))
    def fit(r):
        if r is None: return full
        x0, y0_, x1, y1 = r[0] + ox, r[1] + oy, r[2] + ox, r[3] + oy
        cxr, cyr, w, h = (x0 + x1) / 2, (y0_ + y1) / 2, (x1 - x0) * 1.08, (y1 - y0_) * 1.08
        if w / h > 16 / 9: h = w * 9 / 16
        else: w = h * 16 / 9
        w, h = min(w, PW), min(h, PH)
        x0 = min(max(0, cxr - w / 2), PW - w); y0_ = min(max(0, cyr - h / 2), PH - h)
        return (x0, y0_, x0 + w, y0_ + h)
    rects = [fit(r) for r, _ in steps]
    at = at or list(range(len(steps)))
    mw = W - 110 - (150 + bw + 60)
    mh = int(mw * 9 / 16)
    mini = pad.resize((mw, mh), Image.LANCZOS)
    mask = Image.new("L", (bw * 2, box_h * 2), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, bw * 2 - 1, box_h * 2 - 1], radius=32, fill=255)
    mask = mask.resize((bw, box_h), Image.LANCZOS)
    small = {}                                     # reduced copies of the source for wide views (speed and less aliasing)
    def view(r):
        w = r[2] - r[0]; f = 1
        while w / (f * 2) > bw * 1.5: f *= 2
        if f not in small: small[f] = pad if f == 1 else pad.reduce(f)
        im = small[f]
        return im.resize((bw, box_h), Image.LANCZOS if f > 1 or w > bw else Image.BICUBIC, box=tuple(v / f for v in r))
    def cur(cx):
        i = -1
        for j, s_ in enumerate(at):
            if cx.k >= s_: i = j
        return i
    def draw(im, d, cx):
        header(d, cx, tag, title)
        a0 = ease((cx.t - 0.1) / 0.6)
        if a0 <= 0: return
        i = cur(cx)
        r1 = rects[i] if i >= 0 else full
        r0 = (rects[i - 1] if i >= 1 else full) if i >= 0 else full
        q = ease((cx.since(at[i]) - 0.1) / 1.1) if i >= 0 else 1.0
        r = tuple(r0[j] + (r1[j] - r0[j]) * q for j in range(4))
        x0 = 150
        im.paste(view(r), (x0, y0), mask)
        d.rounded_rectangle([x0, y0, x0 + bw - 1, y0 + box_h - 1], radius=16, outline=(80, 80, 80), width=2)
        # map of the whole picture with the part marked
        mx = x0 + bw + 60
        im.paste(mini, (mx, y0))
        d.rectangle([mx, y0, mx + mw - 1, y0 + mh - 1], outline=(80, 80, 80), width=2)
        if r != full:
            sx, sy = mw / PW, mh / PH
            d.rectangle([mx + r[0] * sx, y0 + r[1] * sy, mx + r[2] * sx, y0 + r[3] * sy], outline=RED, width=4)
        if i >= 0 and steps[i][1]:
            b = ease((cx.since(at[i]) - 0.4) / 0.5)
            ty = y0 + mh + 80
            for j, l in enumerate(steps[i][1].split("\n")):
                d.text((mx + int((1 - b) * 40), ty + j * 58), l, font=F(44 if j == 0 else 34, j == 0), fill=mix(WHITE if j == 0 else GRAY, b), anchor="ls")
                if j == 0:
                    d.rectangle([mx, ty + 16, mx + int(60 * b), ty + 20], fill=RED)
                    ty += 30
    p = Painter(draw, zoom=0.0); return p

def s_theme(tag, title, light, dark, at=1, back=None, shot_h=610, y0=250, labels=("밝은 테마", "어두운 테마")):
    """The same window in two themes: at sentence `at` a red line sweeps left to right and the dark shot replaces
    the light one; at sentence `back` (optional) it sweeps back to light."""
    L, D = _fit_shot(light, shot_h), _fit_shot(dark, shot_h)
    x0 = (W - L.width) // 2
    def draw(im, d, cx):
        header(d, cx, tag, title)
        a0 = ease((cx.t - 0.1) / 0.6)
        if a0 <= 0: return
        f = ease((cx.since(at) - 0.15) / 0.9) if cx.k >= at else 0.0      # 0 light .. 1 dark
        if back is not None and cx.k >= back: f = 1 - ease((cx.since(back) - 0.15) / 0.9)
        im.paste(L, (x0, y0), L)
        cut = int(L.width * f)
        if cut > 0: dc = D.crop((0, 0, cut, shot_h)); im.paste(dc, (x0, y0), dc)
        if 0 < f < 1: d.rectangle([x0 + cut - 3, y0 - 14, x0 + cut + 3, y0 + shot_h + 14], fill=RED)
        lab = labels[1] if f >= 0.5 else labels[0]
        tw = d.textlength(lab, font=F(36, True))
        d.rounded_rectangle([W - 132 - tw, 168, W - 88, 222], radius=12, fill=RED)
        d.text((W - 110 - tw, 208), lab, font=F(36, True), fill=WHITE, anchor="ls")
    p = Painter(draw); p.interject_y = lambda k: 214; return p   # interjections under the name tag in the corner


def _shade(c, k): return tuple(max(0, min(255, int(v * k))) for v in c)


def solid(t, s=420, kind="cube", detail=1.0, col=(200, 200, 200)):
    """Flat-shaded rotating solid drawn with painter's order (no lighting blur). kind: cube | ball | arm."""
    im = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ay, ax = t * 0.8, 0.45 + 0.12 * math.sin(t * 0.6)
    def P(x, y, z):
        x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
        y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
        return (s + x * s * .62, s - y * s * .62, z)
    faces = []
    if kind == "ball":                                 # lat-long sphere; detail 0..1 = coarse .. fine (progressive mesh)
        n = max(3, int(3 + 13 * detail)); m = n * 2
        for i in range(n):
            for j in range(m):
                q = []
                for (a, b) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                    th, ph = math.pi * a / n, 2 * math.pi * b / m
                    q.append((math.sin(th) * math.cos(ph) * .8, math.cos(th) * .8, math.sin(th) * math.sin(ph) * .8))
                faces.append((q, col))
    else:
        boxes = [((-.7, -.7, -.7), (.7, .7, .7), col)] if kind == "cube" else [
            ((-.8, -.85, -.5), (.8, -.65, .5), (90, 90, 90)), ((-.12, -.65, -.12), (.12, .15, .12), (150, 150, 150)),
            ((-.12, .05, -.12), (.75, .25, .12), (150, 150, 150)), ((.6, -.2, -.16), (.9, .3, .16), RED)]
        for (x0, y0, z0), (x1, y1, z1), c in boxes:
            v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
            for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
                faces.append(([v[i] for i in f], c))
    L = (0.4, 0.7, -0.6)
    out = []
    for q, c in faces:
        pp = [P(*v) for v in q]
        # face normal in model space for flat light
        a, b, e = q[0], q[1], q[2]
        n_ = ((b[1] - a[1]) * (e[2] - a[2]) - (b[2] - a[2]) * (e[1] - a[1]), (b[2] - a[2]) * (e[0] - a[0]) - (b[0] - a[0]) * (e[2] - a[2]),
              (b[0] - a[0]) * (e[1] - a[1]) - (b[1] - a[1]) * (e[0] - a[0]))
        ln = math.sqrt(sum(x * x for x in n_)) or 1
        nv = P(*(n_[i] / ln for i in range(3)))
        lit = 0.55 + 0.45 * abs((nv[0] - s) / (s * .62) * L[0] + (s - nv[1]) / (s * .62) * L[1])
        out.append((sum(p[2] for p in pp) / len(pp), [(p[0], p[1]) for p in pp], _shade(c, lit)))
    for _, pts, c in sorted(out, key=lambda o: -o[0]):
        d.polygon(pts, fill=c, outline=(30, 30, 30) if kind == "ball" else None)
    return im.resize((s, s), Image.LANCZOS)


# ---------------------------------------------------------------- short names
# yapreel.scenes.big(...) == s_big(...), and so on.
image, big, bullets, flow, terminal, chat = s_image, s_big, s_bullets, s_flow, s_terminal, s_chat
cards, bars, facts, shot, gallery, zoom, theme = s_cards, s_bars, s_facts, s_shot, s_gallery, s_zoom, s_theme
