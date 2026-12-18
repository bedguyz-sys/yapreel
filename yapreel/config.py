"""Settings shared by every module. Change them before calling make_video(), e.g.

    import yapreel
    yapreel.set_theme(accent=(60, 140, 255))
    yapreel.config.FONT_REGULAR = "/path/to/MyFont.ttf"
"""
import os, sys

# ---------------------------------------------------------------- stage
# Every scene is drawn on a 1920x1080 stage. The output frame is either that stage (layout "landscape")
# or a 1080x1920 vertical frame with the stage in the middle (layout "shorts"), see render.LAYOUTS.
W, H, FPS = 1920, 1080, 30

# ---------------------------------------------------------------- colours (flat, no gradients)
BG = (14, 14, 14)
WHITE = (255, 255, 255)
RED = (236, 74, 78)          # the accent colour; the name stays RED for short code, set_theme(accent=...) changes it
GRAY = (190, 190, 190)
DIM = (120, 120, 120)
CARD = (34, 34, 34)

# ---------------------------------------------------------------- timing (seconds)
GAP = 0.35                   # silence after each sentence
SCENE_GAP = 0.8              # extra silence at the end of a scene
GAG_GAP = 0.6                # extra silence after a sentence with a thought bubble or an interjection, to read it
WIN = 1.9                    # seconds after a sentence starts during which its items animate
LEAD = 0.6                   # quiet moment before the first word

# ---------------------------------------------------------------- audio
SR, CH = 48000, 2            # narration track: 48 kHz stereo 16-bit
MUSIC = True                 # quiet background beat under the narration (yapreel.music, made from scratch)
MUSIC_LEVEL = (0.055, 0.12)  # beat level while someone speaks / in pauses

# ---------------------------------------------------------------- English inside a script
# A sentence whose spoken text starts with "@en " is read by an English voice: the speaker's `voice_en`
# (Character(..., voice_en=Voice(...)) or "voice_en" in character.json), else EN_VOICE below.
# For Typecast give the English voice language="eng", e.g. Voice(engine="typecast", voice_id="tc_...", language="eng").
EN_VOICE = {"engine": "edge", "name": "en-US-JennyNeural", "rate": "+5%"}
EN_MIX = False               # True: English words inside a non-English sentence are read by the English voice and
                             # spliced in. Experimental: the joins can sound choppy, so it is off by default.

# ---------------------------------------------------------------- characters on screen
SHOW_SPEAKER = True          # False: voices only, no character pictures or thought bubbles in the frame (e.g. when
                             # your footage or background already shows the speaker); make_video(show_speaker=...) too

# ---------------------------------------------------------------- fonts (None = found automatically, see fonts.py)
FONT_REGULAR = os.environ.get("YAPREEL_FONT")
FONT_BOLD = os.environ.get("YAPREEL_FONT_BOLD")
FONT_MONO = os.environ.get("YAPREEL_FONT_MONO")
FONT_EMOJI = os.environ.get("YAPREEL_FONT_EMOJI")

# ---------------------------------------------------------------- branding (all optional)
LOGO = None                  # path to a PNG drawn small in the top-right corner of every slide (your own logo)
PRONOUNCE = {}               # {"written": "spoken"}: words the voice should read differently, e.g. {"GUI": "구이"}

# ---------------------------------------------------------------- cache
CACHE_DIR = os.environ.get("YAPREEL_CACHE") or os.path.join(os.path.expanduser("~"), ".cache", "yapreel")


def set_theme(accent=None, bg=None, text=None, gray=None, card=None):
    """Change the colours everywhere (call before make_video)."""
    new = {}
    if accent is not None: new["RED"] = tuple(accent)
    if bg is not None: new["BG"] = tuple(bg)
    if text is not None: new["WHITE"] = tuple(text)
    if gray is not None: new["GRAY"] = tuple(gray)
    if card is not None: new["CARD"] = tuple(card)
    # modules copied the names at import time ("from .config import RED"): update those copies too
    for name, mod in list(sys.modules.items()):
        if mod is not None and (name == __name__ or name.startswith(__package__ + ".")):
            for k, v in new.items():
                if hasattr(mod, k): setattr(mod, k, v)
    from . import fonts
    fonts.F.cache_clear()
