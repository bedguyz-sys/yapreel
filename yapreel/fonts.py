"""Font lookup. Korean-capable fonts first (they also cover Latin), on Windows, macOS and Linux.
Set yapreel.config.FONT_REGULAR / FONT_BOLD / FONT_MONO / FONT_EMOJI (or the YAPREEL_FONT* environment variables)
to use your own files."""
import functools, glob, os, sys, warnings
from PIL import Image, ImageDraw, ImageFont
from . import config

# (path or glob pattern, face index inside a .ttc)
_REGULAR = [
    ("C:/Windows/Fonts/malgun.ttf", 0),                                   # Windows: Malgun Gothic
    ("C:/Windows/Fonts/NotoSansKR-VF.ttf", 0),
    ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 0),                    # macOS
    ("/Library/Fonts/AppleGothic.ttf", 0),
    ("/System/Library/Fonts/Supplemental/AppleGothic.ttf", 0),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 1),        # Linux: fonts-noto-cjk (index 1 = KR)
    ("/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc", 1),
    ("/usr/share/fonts/google-noto-cjk/NotoSansCJK-Regular.ttc", 1),
    ("/usr/share/fonts/truetype/nanum/NanumGothic.ttf", 0),               # Linux: fonts-nanum
    ("/usr/share/fonts/**/NotoSansKR*.ttf", 0),
    ("/usr/share/fonts/**/NanumGothic*.ttf", 0),
    ("C:/Windows/Fonts/arial.ttf", 0),                                     # no Korean font: Latin only
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 0),
]
_BOLD = [
    ("C:/Windows/Fonts/malgunbd.ttf", 0),
    ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 6),                    # index 6 = Bold
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 1),
    ("/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc", 1),
    ("/usr/share/fonts/google-noto-cjk/NotoSansCJK-Bold.ttc", 1),
    ("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", 0),
    ("/usr/share/fonts/**/NanumGothicBold*.ttf", 0),
]
_MONO = [
    ("C:/Windows/Fonts/consola.ttf", 0),
    ("/System/Library/Fonts/Menlo.ttc", 0),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 0),
    ("/usr/share/fonts/**/DejaVuSansMono.ttf", 0),
]
_MONO_BOLD = [
    ("C:/Windows/Fonts/consolab.ttf", 0),
    ("/System/Library/Fonts/Menlo.ttc", 1),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 0),
]
# colour emoji fonts only load at their bitmap size
_EMOJI = [
    ("C:/Windows/Fonts/seguiemj.ttf", 109),
    ("/System/Library/Fonts/Apple Color Emoji.ttc", 160),
    ("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109),
    ("/usr/share/fonts/noto/NotoColorEmoji.ttf", 109),
]


def _find(cands):
    for pat, idx in cands:
        hits = sorted(glob.glob(pat, recursive=True)) if any(c in pat for c in "*?[") else ([pat] if os.path.exists(pat) else [])
        for p in hits:
            return p, idx
    return None


@functools.lru_cache(maxsize=None)
def _resolve(kind):
    user = {"regular": config.FONT_REGULAR, "bold": config.FONT_BOLD, "mono": config.FONT_MONO,
            "monobold": config.FONT_MONO, "emoji": config.FONT_EMOJI}[kind]
    if user:
        return user, 0
    table = {"regular": _REGULAR, "bold": _BOLD + _REGULAR, "mono": _MONO + _REGULAR,
             "monobold": _MONO_BOLD + _MONO + _REGULAR, "emoji": []}[kind]
    hit = _find(table)
    if hit is None and kind == "regular":
        warnings.warn("yapreel: no Korean/Latin TrueType font found; set yapreel.config.FONT_REGULAR "
                      "(Linux: sudo apt install fonts-noto-cjk)")
    return hit


@functools.lru_cache(maxsize=None)
def F(px, bold=False, mono=False):
    """F(size, bold, mono) -> PIL font. Cached."""
    kind = ("monobold" if bold else "mono") if mono else ("bold" if bold else "regular")
    hit = _resolve(kind)
    if hit is None:
        return ImageFont.load_default(px)
    try:
        return ImageFont.truetype(hit[0], px, index=hit[1])
    except OSError:
        return ImageFont.truetype(hit[0], px)


@functools.lru_cache(maxsize=None)
def _emoji_font():
    if config.FONT_EMOJI:
        cands = [(config.FONT_EMOJI, s) for s in (109, 136, 160, 64)]
    else:
        cands = [(p, s) for p, s in _EMOJI if os.path.exists(p)]
    for p, s in cands:
        try:
            return ImageFont.truetype(p, s)
        except OSError:
            continue
    return None


def is_emoji(ch):
    o = ord(ch)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or o in (0xFE0F, 0x200D)


def runs(line):
    """split a line into [text, is_emoji] runs"""
    out = []
    for ch in line:
        e = is_emoji(ch)
        if out and out[-1][1] == e: out[-1][0] += ch
        else: out.append([ch, e])
    return out


@functools.lru_cache(maxsize=None)
def emoji_pic(txt, size):
    """colour emoji drawn `size` px high (RGBA), or None when no colour emoji font is installed"""
    ef = _emoji_font()
    if ef is None:
        return None
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    try:
        l, t, r, b = probe.textbbox((0, 0), txt, font=ef, embedded_color=True)
    except Exception:
        return None
    if r - l < 2 or b - t < 2:
        return None
    im = Image.new("RGBA", (r - l + 4, b - t + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - l, 2 - t), txt, font=ef, embedded_color=True)
    return im.resize((max(1, int(im.width * size / im.height)), size), Image.LANCZOS)


def describe():
    """which font files were picked (for bug reports)"""
    return {k: _resolve(k) for k in ("regular", "bold", "mono", "monobold")} | {"emoji": bool(_emoji_font())}
