"""Variety-show extras, shown but never spoken:

  thought bubble   the speaker's inner thought: small dots rise from the head, then a round accent-coloured bubble
                   pops (with a short sound). Script: line("...", thought="속마음") or add_thoughts(SCENES, {...}).
  interjection     someone off-screen cuts in: a grey chat bubble drops from the top-right corner with a soft
                   "ding". Script: line("...", interject="잠깐!") or add_interjections(SCENES, {...}).
                   Text starting with ">" waits until the sentence has been said (a cut-in after the line).

Sounds are synthesised here (no samples)."""
import functools
import numpy as np
from PIL import Image, ImageDraw
from .config import RED, SR
from .fonts import F, runs, emoji_pic


# ---------------------------------------------------------------- pictures

@functools.lru_cache(maxsize=None)
def thought_bubble(text, px=44):
    """round accent bubble with the thought; colour emoji drawn with the emoji font when one is installed"""
    f = F(px, True); es = int(px * 0.86)
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    lines = text.split("\n")
    def parts(l):
        out = []
        for t, e in runs(l):
            pe = emoji_pic(t, es) if e else None
            out.append((t, pe))
        return out
    def width(l): return sum(pe.width + 4 if pe is not None else probe.textlength(t, font=f) for t, pe in parts(l))
    tw = max(width(l) for l in lines); lh = int(px * 1.32)
    w, h = int(tw + 60), int(len(lines) * lh + 30)
    w = max(w, h)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=min(h // 2, 40), fill=RED + (255,))
    for k, l in enumerate(lines):
        cy = 15 + lh * k + lh / 2; x = (w - width(l)) / 2
        for t, pe in parts(l):
            if pe is not None:
                im.alpha_composite(pe, (int(x + 2), int(cy - es / 2))); x += pe.width + 4
            else:
                d.text((x, cy), t, font=f, fill=(255, 255, 255, 255), anchor="lm"); x += probe.textlength(t, font=f)
    return im


@functools.lru_cache(maxsize=None)
def interject_bubble(text, px=40):
    """grey bubble whose tail points up at the top-right corner (the off-screen voice / your logo)"""
    f = F(px)
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    lines = text.split("\n"); lh = int(px * 1.35)
    tw = max(probe.textlength(l, font=f) for l in lines)
    w, h = int(tw + 60), int(len(lines) * lh + 30)
    im = Image.new("RGBA", (w + 4, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    tx = max(30, w - 150)
    d.polygon([(tx, 40), (tx + 60, 40), (tx + 50, 0)], fill=(62, 62, 62, 245))
    d.rounded_rectangle([0, 36, w, 36 + h], radius=22, fill=(62, 62, 62, 245))
    for k, l in enumerate(lines):
        d.text((30, 36 + 15 + lh * k + lh / 2), l, font=f, fill=(240, 240, 240, 255), anchor="lm")
    return im


# ---------------------------------------------------------------- sounds

_rng = np.random.default_rng(7)
def _hz(m): return 440.0 * 2 ** ((m - 69) / 12)


def sting(kind="pop"):
    """short sound under a thought bubble: pop | hit | sad | yawn | ding (mono float32, peak 0.3)"""
    if kind == "ding":                                  # two soft notes, a messenger ping
        n = int(0.5 * SR); t = np.arange(n) / SR
        x = np.sin(2 * np.pi * 1318.5 * t) * np.exp(-t / 0.09) * (t < 0.12)
        t2 = np.clip(t - 0.1, 0, None)
        x = x + np.sin(2 * np.pi * 1760.0 * t2) * np.exp(-t2 / 0.16) * (t >= 0.1)
        return (x * 0.16).astype(np.float32)
    if kind == "hit":                                   # surprise: low boom + bright chord
        n = int(0.7 * SR); t = np.arange(n) / SR
        boom = np.sin(2 * np.pi * np.cumsum(38 + 70 * np.exp(-t * 18)) / SR) * np.exp(-t / 0.35)
        stab = sum(np.sin(2 * np.pi * _hz(m) * t) for m in (54, 61, 66, 70)) / 4 * np.exp(-t / 0.25)
        x = boom * 0.9 + stab * 0.6 + _rng.standard_normal(n) * np.exp(-t / 0.05) * 0.3
    elif kind == "sad":                                 # falling "wah wah wah waaah"
        parts = []
        for m, d in ((63, 0.32), (62, 0.32), (61, 0.32), (60, 1.0)):
            n = int(d * SR); t = np.arange(n) / SR
            f = _hz(m) * (1 + (0.015 * np.sin(2 * np.pi * 6 * t) if d > 0.5 else 0))
            ph = 2 * np.pi * np.cumsum(f) / SR
            tone = np.sin(ph) + 0.6 * np.sin(2 * ph) + 0.4 * np.sin(3 * ph) + 0.25 * np.sin(4 * ph)
            wah = 0.55 + 0.45 * np.sin(np.pi * np.minimum(1, t / (d * 0.9)))
            parts.append(tone * wah * np.minimum(1, t / 0.02) * np.minimum(1, (d - t) / 0.05))
        x = np.concatenate(parts) * 0.5
    elif kind == "yawn":                                # slow falling glide
        n = int(1.1 * SR); t = np.arange(n) / SR
        ph = 2 * np.pi * np.cumsum(520 * np.exp(-t * 0.9)) / SR
        x = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.sin(np.pi * t / t[-1]) ** 1.5 * 0.7
    else:                                               # pop: short rising chirp
        n = int(0.13 * SR); t = np.arange(n) / SR
        x = np.sin(2 * np.pi * np.cumsum(520 + 1100 * (t / t[-1])) / SR) * np.exp(-t * 28) * np.minimum(1, t * 400)
    return (x / max(1e-6, np.abs(x).max()) * 0.3).astype(np.float32)


def split_sound(thought):
    """'(hit)속마음' -> ('hit', '속마음'); no tag -> ('pop', text)"""
    for k in ("pop", "hit", "sad", "yawn", "none"):
        if thought.startswith("(%s)" % k):
            return k, thought[len(k) + 2:]
    return "pop", thought


# ---------------------------------------------------------------- script helpers

def _attach(SCENES, table, field, what):
    from .render import norm_line
    out = [(p, [norm_line(x) for x in sents]) for p, sents in SCENES]
    for key, val in table.items():
        hits = [x for _, sents in out for x in sents if key in x["sub"]]
        if len(hits) != 1:   # each key must match exactly one subtitle, so an edited sentence is noticed
            raise SystemExit("%s key %r matches %d subtitles" % (what, key, len(hits)))
        hits[0][field] = val
    return out


def add_thoughts(SCENES, THOUGHTS):
    """THOUGHTS = {words in a subtitle: thought bubble text}"""
    return _attach(SCENES, THOUGHTS, "thought", "thought")


def add_interjections(SCENES, LINES):
    """LINES = {words in a subtitle: interjection text, or a list of them shown one under another}"""
    return _attach(SCENES, LINES, "interject", "interjection")


add_gags, add_nags = add_thoughts, add_interjections
