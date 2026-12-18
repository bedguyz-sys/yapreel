"""A character = one folder of transparent PNGs. Swap the folder, swap the character.

    my_char/
      character.json        name, voice, pose rules (all optional)
      idle_0.png            pose "idle", mouth closed
      idle_1.png            pose "idle", mouth half open
      idle_2.png            pose "idle", mouth open
      point_0.png ...       more poses, same three mouths (a pose may also be a single idle.png: no moving mouth)

character.json (every key optional):
    {
      "name": "Pip",
      "voice": {"engine": "edge", "name": "ko-KR-InJoonNeural", "rate": "+10%", "pitch": "+0Hz", "speed": 1.0},
      "voice_en": {"engine": "edge", "name": "en-US-GuyNeural"},   # reads "@en " sentences (default: config.EN_VOICE)
      "cycle": ["idle", "point"],            # poses used in turn (a new one every 2 sentences)
      "thinking": "think",                    # pose while a thought bubble is up
      "keywords": {"happy": ["hello", "안녕", "축하"], "surprised": ["?!", "진짜"]}   # first pose whose word is said
    }
Pictures may be any size; they are cropped to their visible pixels and scaled to the height the layout asks for.
The mouth follows the real loudness of the voice (closed / half / open), held at least 1/15 s."""
import json, math, os
import numpy as np
from PIL import Image
from .voice import Voice


class Character:
    def __init__(self, folder, name=None, voice=None, side=None, hue_shift=0, tag=None, voice_en=None):
        """folder: the character folder. name/voice override character.json; side 'left' or 'right' (default: by
        cast order); hue_shift (degrees) recolours the pictures, e.g. a twin of the same character in another colour;
        tag: the speaker tag used in scripts, "[tag] text" (default: name); voice_en: the voice for "@en " sentences
        and English words with config.EN_MIX (default: "voice_en" in character.json, else config.EN_VOICE)."""
        self.folder = folder
        cfg_path = os.path.join(folder, "character.json")
        self.cfg = json.load(open(cfg_path, encoding="utf-8")) if os.path.exists(cfg_path) else {}
        self.name = name or self.cfg.get("name") or os.path.basename(os.path.normpath(folder))
        self.tag = tag or self.name
        v = voice if voice is not None else self.cfg.get("voice")
        self.voice = v if isinstance(v, Voice) else Voice.from_dict(v)
        ve = voice_en if voice_en is not None else self.cfg.get("voice_en")
        self.voice_en = ve if ve is None or isinstance(ve, Voice) else Voice.from_dict(ve)
        self.side, self.hue_shift = side, hue_shift
        self.poses = self._scan()
        if not self.poses:
            raise FileNotFoundError("no pose pictures (<pose>_0.png .. _2.png) in " + folder)
        self.cycle = [p for p in self.cfg.get("cycle", sorted(self.poses)) if p in self.poses] or sorted(self.poses)
        self.thinking = self.cfg.get("thinking") if self.cfg.get("thinking") in self.poses else self.cycle[0]
        self.keywords = {p: w for p, w in self.cfg.get("keywords", {}).items() if p in self.poses}
        self._cache = {}

    def _scan(self):
        poses = {}
        for fn in os.listdir(self.folder):
            if not fn.lower().endswith(".png"): continue
            base = fn[:-4]
            if len(base) > 2 and base[-2] == "_" and base[-1] in "012":
                poses.setdefault(base[:-2], {})[int(base[-1])] = os.path.join(self.folder, fn)
            else:
                poses.setdefault(base, {})[-1] = os.path.join(self.folder, fn)
        return poses

    def pose_for(self, i, text, thinking=False, explicit=None):
        """pose for sentence i: explicit > thinking > first keyword heard > the cycle"""
        if explicit in self.poses: return explicit
        if thinking: return self.thinking
        low = text.lower()
        for pose, words in self.keywords.items():
            if any(w.lower() in low for w in words): return pose
        return self.cycle[(i // 2) % len(self.cycle)]

    def _load(self, path):
        im = Image.open(path).convert("RGBA")
        if self.hue_shift:
            a = im.getchannel("A")
            hsv = np.asarray(im.convert("RGB").convert("HSV")).copy()
            hsv[:, :, 0] = (hsv[:, :, 0].astype(int) + int(self.hue_shift / 360 * 256)) % 256
            im = Image.fromarray(hsv, "HSV").convert("RGB").convert("RGBA"); im.putalpha(a)
        return im

    def image(self, pose, mouth, h, dim=False):
        """RGBA picture of `pose` with mouth 0/1/2, cropped to its visible pixels, `h` px high (dim = a bit darker,
        for the one who is listening)"""
        k = (pose, mouth, h, dim)
        if dim and k not in self._cache:
            im = self.image(pose, mouth, h).copy()
            a = im.getchannel("A"); im = Image.eval(im.convert("RGB"), lambda v: int(v * 0.72)).convert("RGBA")
            im.putalpha(a); self._cache[k] = im
        if k not in self._cache:
            files = self.poses[pose]
            path = files.get(mouth) or files.get(0) or files.get(-1) or next(iter(files.values()))
            ref = files.get(0) or files.get(-1) or path            # crop box from the closed-mouth picture, so the
            box = Image.open(ref).getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()   # 3 mouths line up
            im = self._load(path).crop(box)
            self._cache[k] = im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS)
        return self._cache[k]


def mouth_level(talk, T):
    """0/1/2 mouth from the voice level. talk = (start time, dB per 20 ms relative to the loudest)."""
    if not talk: return 0
    Tq = math.floor(T * 15) / 15; k = int((Tq - talk[0]) * 50)
    if not 0 <= k < len(talk[1]): return 0
    lv = float(np.mean(talk[1][max(0, k - 1):k + 2]))
    st = 2 if lv > -9 else 1 if lv > -21 else 0
    if st == 2 and math.floor(T * 6) % 3 == 2: st = 1          # a held vowel still moves a little
    return st
