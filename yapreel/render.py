"""Script -> narration track -> frames -> MP4.

A script is SCENES = [(painter, [sentence, ...]), ...]. A sentence is one of
    "text"                                  subtitle, also spoken
    ("subtitle", "spoken text" or None, thought, interjection)      (the tuple may stop early)
    line("text", who="Bo", thought="...", interject="...", pose="happy", say="spoken text")
    "[Bo] text"                             a speaker tag in front picks the character (duets)
    ("subtitle", wav_clip("clip.wav"))      play a recorded sound instead of a voice
"""
import bisect, math, os, re, sys, time, wave
import numpy as np
from PIL import Image, ImageDraw
from . import config, export, gags as G, voice as V
from .character import Character, mouth_level
from .config import W, H, BG, RED, FPS, SR, CH
from .fonts import F
from .scenes import Cx, clamp, ease

# ---------------------------------------------------------------- layouts

class Layout:
    def __init__(self, name, size, stage_at, sub_px, sub_bottom, sub_maxw, char_h, char_bottom, char_margin,
                 interject_at, logo_at, logo_h):
        # stage_at: (x, y, scale) of the whole stage, or a box (x0, y0, x1, y1): each scene's content is cut out
        # of the stage and fitted into it (shorts: slides are made for 16:9, the box makes their content bigger)
        self.name, self.size, self.stage_at = name, size, stage_at
        self.sub_px, self.sub_bottom, self.sub_maxw = sub_px, sub_bottom, sub_maxw
        self.char_h, self.char_bottom, self.char_margin = char_h, char_bottom, char_margin
        self.interject_at, self.logo_at, self.logo_h = interject_at, logo_at, logo_h   # (right edge, top)


LAYOUTS = {
    # the stage is the frame; characters stand in the bottom corners, the subtitle between them
    "landscape": Layout("landscape", (1920, 1080), (0, 0, 1.0), 40, 1080 - 52, None, 300, 1080 - 14, 30,
                        (1920 - 140, 128), (1920 - 140, 60), 58),
    # vertical shorts: interjections up top, the stage (scaled) in the middle, big subtitle, characters at the bottom
    "shorts": Layout("shorts", (1080, 1920), (40, 190, 1040, 1010), 58, 1268, 960, 600, 1900, 40,
                     (1040, 120), (1040, 50), 60),
}


# ---------------------------------------------------------------- script lines

def line(sub, say=None, who=None, thought=None, interject=None, pose=None):
    """one sentence with options (see module help)"""
    return {"sub": sub, "say": say, "who": who, "thought": thought, "interject": interject, "pose": pose}


def wav_clip(path):
    """a sentence whose sound is a recorded wav: ("subtitle", wav_clip("clip.wav"))"""
    return "@wav:" + os.path.abspath(path)


def norm_line(x):
    if isinstance(x, dict):
        d = dict(x)
    elif isinstance(x, str):
        d = {"sub": x}
    else:
        x = list(x) + [None] * 4
        d = {"sub": x[0], "say": x[1], "thought": x[2], "interject": x[3]}
    for k in ("say", "who", "thought", "interject", "pose"):
        d.setdefault(k, None)
    return d


_TAG = re.compile(r"^\[([^\]]+)\]\s*")


def _resolve(lines, cast):
    by = {}
    for c in cast:
        by[c.tag.lower()] = c; by[c.name.lower()] = c
    for d in lines:
        m = _TAG.match(d["sub"])
        if m and m.group(1).lower() in by:
            d["who"] = d["who"] or m.group(1); d["sub"] = d["sub"][m.end():]
        if d["say"] and not d["say"].startswith("@wav:"):
            m = _TAG.match(d["say"])
            if m and m.group(1).lower() in by:
                d["who"] = d["who"] or m.group(1); d["say"] = d["say"][m.end():]
        w = d["who"]
        if isinstance(w, str):
            if w.lower() not in by: raise SystemExit("unknown speaker %r (cast: %s)" % (w, [c.name for c in cast]))
            w = by[w.lower()]
        d["who"] = w or (cast[0] if cast else None)
        if not d["say"]: d["say"] = d["sub"]
        d["sub"] = V.split_emotion(d["sub"])[1]
        if d["sub"].startswith(V.EN_PREFIX): d["sub"] = d["sub"][len(V.EN_PREFIX):]


# ---------------------------------------------------------------- audio

def _trim(data, th=300):
    """drop silence at both ends of a sentence (16-bit, config.CH channels) and add 5 ms fades"""
    a = np.frombuffer(data, np.int16).reshape(-1, CH).copy()
    loud = np.nonzero(np.abs(a).max(axis=1) >= th)[0]
    if not len(loud): return a.tobytes()
    s = max(0, loud[0] - int(SR * 0.03)); e = min(len(a), loud[-1] + 1 + int(SR * 0.08))
    a = a[s:e].astype(np.float32)
    fade = min(int(SR * 0.005), len(a) // 2)
    if fade:
        g = (np.arange(fade) / fade)[:, None]; a[:fade] *= g; a[-fade:] *= g[::-1]
    return a.astype(np.int16).tobytes()


def _clip_audio(path, rms):
    """recorded wav -> our format, loudness matched to the narration"""
    a, sr = V.read_wav(path)
    loud = a[np.abs(a) > 300]
    if len(loud): a = a * min(4.0, rms / float(np.sqrt((loud ** 2).mean())))
    return V.to_out(np.clip(a, -32000, 32000), sr)


def _mean_rms(paths):
    v = []
    for p in paths[:12]:
        a, _ = V.read_wav(p); a = a[np.abs(a) > 300]
        if len(a): v.append(float(np.sqrt((a ** 2).mean())))
    return sum(v) / len(v) if v else 3000.0


def _speech(lines, build):
    todo = [(i, d) for i, d in enumerate(lines) if not d["say"].startswith("@wav:")]
    print("  voice: %d sentences (cached ones are reused)" % len(todo), flush=True)
    new = 0
    for n, (i, d) in enumerate(todo):
        print("\r  voice %d/%d" % (n + 1, len(todo)), end="", flush=True)
        v = d["who"].voice if d["who"] else V.Voice()
        ve = V.english_voice(d["who"].voice_en if d["who"] else None)
        out = os.path.join(build, "a%03d.wav" % i); tag = out + ".key"
        key = "%s|%s|%s|%s|%s|%s" % (v.key(d["say"]), v.speed, config.SR, ve.key(""), ve.speed, config.EN_MIX)
        if os.path.exists(out) and os.path.exists(tag) and open(tag, encoding="utf-8").read() == key:
            continue
        new += V.synth_line(d["say"], v, ve, out)
        open(tag, "w", encoding="utf-8").write(key)
    print("\r  voice: done (%d downloaded)          " % new, flush=True)


def _narration(lines, build, music_on):
    """one WAV: each sentence + silence. Fills each line's start, talk levels, thought / interjection times."""
    nar_rms = _mean_rms([os.path.join(build, "a%03d.wav" % i) for i, d in enumerate(lines) if not d["say"].startswith("@wav:")])
    path = os.path.join(build, "narration.wav")
    chunks = [b"\0\0" * CH * int(SR * config.LEAD)]
    total = 0.0
    for i, d in enumerate(lines):
        if d["say"].startswith("@wav:"):
            frames = _clip_audio(d["say"][5:], nar_rms)
        else:
            with wave.open(os.path.join(build, "a%03d.wav" % i)) as w: frames = _trim(w.readframes(w.getnframes()))
        dur = len(frames) / (2 * CH * SR)
        inter = d["interject"]; il = list(inter) if isinstance(inter, (list, tuple)) else ([inter] if inter else [])
        gap = config.GAP + (config.SCENE_GAP if d["last"] else 0) + (config.GAG_GAP if d["thought"] else 0) \
            + (config.GAG_GAP if il else 0) + (0.9 if any(str(x).startswith(">") for x in il) else 0)
        lead = config.LEAD if i == 0 else 0
        d["start"] = total
        if not d["say"].startswith("@wav:"):                # voice level, 50 per second, for the moving mouth
            v_ = np.frombuffer(frames, np.int16).astype(np.float32).reshape(-1, CH).mean(1); h_ = SR // 50
            e_ = np.sqrt((v_[: len(v_) // h_ * h_].reshape(-1, h_) ** 2).mean(1)); db_ = 20 * np.log10(e_ + 1)
            d["talk"] = (total + lead, db_ - (db_.max() if len(db_) else 0))
        else:
            d["talk"] = None
        d["thought_t"] = total + lead + max(0.4, dur * 0.62) if d["thought"] else None
        d["inter"] = [str(x) for x in il]
        d["inter_t"] = [total + lead + (dur + 0.05 if str(x).startswith(">") else 0.1 + 0.8 * m) for m, x in enumerate(il)]
        chunks += [frames, b"\0\0" * CH * int(SR * gap)]
        total += dur + gap + lead
    a = np.frombuffer(b"".join(chunks), np.int16).astype(np.float32).reshape(-1, CH)
    a = a.copy()
    for d in lines:                                          # sounds under thoughts and interjections
        if d["thought"]:
            kind, _ = G.split_sound(d["thought"])
            if kind != "none": _mix(a, G.sting(kind) * 30000, d["thought_t"])
        for t in d["inter_t"]:
            _mix(a, G.sting("ding") * 30000, t)
    if music_on:                                             # background beat, lower while someone speaks
        from . import music
        bed = music.beat(len(a) / SR + 1)[: len(a)] * 32767
        hop = SR // 50
        env = np.abs(a.mean(axis=1))[: len(a) // hop * hop].reshape(-1, hop).max(axis=1)
        speak = np.convolve((env > 600).astype(np.float32), np.ones(15), "same") > 0
        lo, hi = config.MUSIC_LEVEL
        g = np.where(speak, lo, hi).astype(np.float32)
        for i, d in enumerate(lines):                        # no beat under recorded clips
            if d["say"].startswith("@wav:"):
                e = lines[i + 1]["start"] if i + 1 < len(lines) else total
                g[int(d["start"] * 50): int(e * 50) + 1] = 0
        g = np.convolve(g, np.ones(12) / 12, "same")
        gs = np.repeat(g, hop)[: len(a)]
        gs = np.pad(gs, (0, len(a) - len(gs)), constant_values=gs[-1] if len(gs) else 0)
        a += bed * gs[:, None]
    V.write_wav(path, np.clip(a, -32768, 32767).astype(np.int16).tobytes())
    return path, total


def _mix(a, x, T):
    k = int(T * SR); n = len(x)
    if 0 <= k and k + n < len(a): a[k:k + n] += x[:, None]


# ---------------------------------------------------------------- pictures on top of the stage

def _blend(arr, im, x, y, k=1.0):
    """alpha-blend RGBA PIL image onto arr at (x, y), clipped to the frame"""
    x, y = int(x), int(y); h, w = arr.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(w, x + im.width), min(h, y + im.height)
    if x1 <= x0 or y1 <= y0: return
    s = np.asarray(im)[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    m = s[:, :, 3:] / 255.0 * k
    reg = arr[y0:y1, x0:x1].astype(np.float32)
    arr[y0:y1, x0:x1] = (reg * (1 - m) + s[:, :, :3] * m).astype(np.uint8)


def _wrap(text, f, maxw, probe):
    """balanced lines that fit maxw (explicit \\n kept)"""
    if "\n" in text: return text.split("\n")
    if probe.textlength(text, font=f) <= maxw: return [text]
    words = text.split(" ")
    for n in range(2, 6):
        best = None
        def rec(start, left, acc):                            # try every split into n lines (sentences are short)
            nonlocal best
            if left == 1:
                l = " ".join(words[start:]); acc = acc + [l]
                m = max(probe.textlength(x, font=f) for x in acc)
                if best is None or m < best[0]: best = (m, acc)
                return
            for c in range(start + 1, len(words) - left + 2):
                rec(c, left - 1, acc + [" ".join(words[start:c])])
        if len(words) >= n and len(words) <= 40: rec(0, n, [])
        if best and best[0] <= maxw: return best[1]
    # very long words: hard wrap by characters
    out, cur = [], ""
    for ch in text:
        if probe.textlength(cur + ch, font=f) > maxw and cur: out.append(cur); cur = ch
        else: cur += ch
    return out + [cur]


def subtitle_image(text, px, maxw):
    """RGBA: centred white words with a soft dark edge and an accent bar on the left"""
    f = F(px); probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    lines = _wrap(text, f, maxw, probe)
    lh = int(px * 1.4); tw = int(max(probe.textlength(l, font=f) for l in lines))
    w, h = tw + 90, len(lines) * lh + 30
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k, l in enumerate(lines):
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2)):
            d.text((w / 2 + dx, 15 + lh * k + lh / 2 + dy), l, font=f, fill=(0, 0, 0, 200), anchor="mm")
    d.rectangle([w / 2 - tw / 2 - 34, 20, w / 2 - tw / 2 - 29, h - 20], fill=RED + (255,))
    for k, l in enumerate(lines):
        d.text((w / 2, 15 + lh * k + lh / 2), l, font=f, fill=(245, 245, 245, 255), anchor="mm")
    return im


# ---------------------------------------------------------------- renderer

class Renderer:
    CTOP, CBOT, CMAX = 236, 905, 150                     # stage content band under the header, above the subtitles

    def __init__(self, lines, total, cast, layout, show_speaker=None):
        self.lines, self.total, self.cast, self.L = lines, total, cast, layout
        self.starts = [d["start"] for d in lines]
        self.first, self.count = {}, {}
        for i, d in enumerate(lines):
            self.first.setdefault(d["si"], i); self.count[d["si"]] = self.count.get(d["si"], 0) + 1
        self.cache_key = self.cache_img = None
        self.prev_scene = self.prev_frame = self.cur_scene = None
        self.offsets, self.subs = {}, {}
        self.logo = None
        if config.LOGO:
            lg = Image.open(config.LOGO).convert("RGBA")
            self.logo = lg.resize((max(1, int(lg.width * layout.logo_h / lg.height)), layout.logo_h), Image.LANCZOS)
        # who stands where (config.SHOW_SPEAKER False: voices only, nobody drawn)
        show = config.SHOW_SPEAKER if show_speaker is None else show_speaker
        self.shown = list(cast) if show else []
        n = len(cast); self.side = {}
        for k, c in enumerate(cast):
            self.side[c] = c.side or ("left" if k == 0 else "right")
        if layout.sub_maxw is None:                       # landscape: the subtitle fits between the characters
            cw = max([c.image(c.cycle[0], 0, layout.char_h).width for c in self.shown] or [0])
            sides = set(self.side[c] for c in self.shown)
            self.sub_maxw = layout.size[0] - 2 * (cw + layout.char_margin + 40) if self.shown else layout.size[0] - 360
            self.sub_cx = layout.size[0] / 2 + (0 if len(sides) != 1 else (cw / 2 if "left" in sides else -cw / 2))
        else:
            self.sub_maxw, self.sub_cx = layout.sub_maxw, layout.size[0] / 2
        self.last_pose = {}

    # ---- stage (1920x1080 slide)
    def scene_bounds(self, si):
        a = self.first[si]; b = a + self.count[si]
        return a, self.starts[a], (self.starts[b] if b < len(self.starts) else self.total)

    def final_look(self, si, painter):
        """how the scene looks at its end (no offset): mask of pixels that differ from the background"""
        if ("look", si) not in self.offsets:
            a, s0, s1 = self.scene_bounds(si)
            S = [self.starts[j] - s0 for j in range(a, a + self.count[si])]
            cx = Cx(len(S) - 1, s1 - s0 - 0.05, S, s1 - s0)
            im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); painter.draw(im, d, cx)
            for p, x, y in painter.sprites(cx):
                im.paste(p, (int(x - p.width / 2), int(y - p.height / 2)), p)
            self.offsets[("look", si)] = np.abs(np.asarray(im).astype(int) - np.array(BG)).max(axis=2) > 14
        return self.offsets[("look", si)]

    def box(self, si, painter):
        """shorts: the part of the stage that holds this scene's content (x0, y0, x1, y1), with a margin"""
        if ("box", si) not in self.offsets:
            m = self.final_look(si, painter); off = self.offset(si, painter)
            if off:                                    # the band under the header is moved down by the offset
                m = m.copy(); band = m[self.CTOP:self.CBOT - off].copy()
                m[self.CTOP:self.CTOP + off] = False; m[self.CTOP + off:self.CBOT] = band
            ys, xs = np.nonzero(m)
            if len(xs) == 0: b = (0, 0, W, H)
            else: b = (max(0, xs.min() - 50), max(0, ys.min() - 40), min(W, xs.max() + 50), min(H, ys.max() + 40))
            if painter.zoom > 0:                       # leave room for the slow push-in
                cxm, cym = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; k = 1 + painter.zoom
                b = (max(0, int(cxm - (cxm - b[0]) * k)), max(0, int(cym - (cym - b[1]) * k)),
                     min(W, int(cxm + (b[2] - cxm) * k)), min(H, int(cym + (b[3] - cym) * k)))
            self.offsets[("box", si)] = b
        return self.offsets[("box", si)]

    def offset(self, si, painter):
        """move a scene's content down so its final layout sits in the middle of the band"""
        if si in self.offsets: return self.offsets[si]
        off = 0
        if painter.mark and getattr(painter, "center", True):
            band = self.final_look(si, painter)[self.CTOP:self.CBOT].max(axis=1)
            rows = np.nonzero(band)[0]
            if len(rows):
                top, bot = self.CTOP + rows[0], self.CTOP + rows[-1]
                off = int(max(0, min(self.CMAX, (self.CTOP + self.CBOT) / 2 - (top + bot) / 2, self.CBOT - bot)))
        self.offsets[si] = off
        return off

    def stage(self, T, i):
        d_ = self.lines[i]; si, painter = d_["si"], d_["painter"]
        a, s0, s1 = self.scene_bounds(si)
        t = T - s0; k = i - a
        cx = Cx(k, t, [self.starts[j] - s0 for j in range(a, a + self.count[si])], s1 - s0)
        win = painter.win(cx) if getattr(painter, "win", None) else config.WIN
        if self.cache_key == i and cx.since(k) >= win:
            base = self.cache_img
        else:
            base = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(base)
            painter.draw(base, d, cx)
            off = self.offset(si, painter)
            if off:
                band = base.crop((0, self.CTOP, W, self.CBOT - off))
                base.paste(BG, (0, self.CTOP, W, self.CTOP + off)); base.paste(band, (0, self.CTOP + off))
            if cx.since(k) >= win:
                self.cache_key, self.cache_img = i, base
        spr = painter.sprites(cx)
        off = self.offsets.get(si, 0)
        img = base
        if spr:
            img = base.copy()
            for p, x, y in spr:
                img.paste(p, (int(x - p.width / 2), int(y - p.height / 2 + off)), p)
        arr = np.asarray(img)
        z = 1 + painter.zoom * clamp(t / max(cx.dur, 1))  # slow push-in over the scene
        if d_["thought_t"] is not None and 0 <= T - d_["thought_t"] < 0.35:   # punch-in with the thought
            q = (T - d_["thought_t"]) / 0.35
            z *= 1 + 0.035 * math.sin(math.pi * min(1, q * 1.6)) * (1 - q)
        if z > 1.0005:
            import cv2
            M = cv2.getRotationMatrix2D((W / 2, H / 2 - 80), 0, z)
            arr = cv2.warpAffine(arr, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=BG)
        else:
            arr = arr.copy()
        if self.logo is not None and painter.mark and self.L.name == "landscape":
            rx, ty = self.L.logo_at; lx = rx - self.logo.width
            if getattr(painter, "logo_plate", False):
                arr[ty - 12:ty + self.logo.height + 12, lx - 14:lx + self.logo.width + 16] = BG
            _blend(arr, self.logo, lx, ty)
        return arr, t, k

    # ---- whole frame
    def frame(self, T):
        L = self.L; FW, FH = L.size
        i = max(0, bisect.bisect_right(self.starts, T) - 1)
        d_ = self.lines[i]; si, painter = d_["si"], d_["painter"]
        st, t, k = self.stage(T, i)
        if si != self.cur_scene:                         # cross-fade between scenes
            self.prev_scene, self.cur_scene = self.prev_frame, si
        if self.prev_scene is not None and si > 0 and t < 0.4:
            q = ease(t / 0.4)
            st = (self.prev_scene.astype(np.float32) * (1 - q) + st.astype(np.float32) * q).astype(np.uint8)
        else:
            self.prev_frame = st
        sa = L.stage_at
        if len(sa) == 3 and sa == (0, 0, 1.0):
            arr = st.copy() if st is self.prev_frame else st
        else:
            import cv2
            arr = np.empty((FH, FW, 3), np.uint8); arr[:] = BG
            if len(sa) == 3:
                x0, y0, sc = sa; src = st
            else:                                      # fit this scene's content box into the layout's box
                b = self.box(si, painter); src = st[b[1]:b[3], b[0]:b[2]]
                sc = min((sa[2] - sa[0]) / src.shape[1], (sa[3] - sa[1]) / src.shape[0], 1.0)
                x0 = int((sa[0] + sa[2] - src.shape[1] * sc) / 2); y0 = int((sa[1] + sa[3] - src.shape[0] * sc) / 2)
            sm = cv2.resize(src, (max(1, int(src.shape[1] * sc)), max(1, int(src.shape[0] * sc))),
                            interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_LINEAR)
            arr[y0:y0 + sm.shape[0], x0:x0 + sm.shape[1]] = sm
            if self.logo is not None:
                _blend(arr, self.logo, L.logo_at[0] - self.logo.width, L.logo_at[1])
        f = clamp((T - self.starts[i]) / 0.15)
        # subtitle
        if i not in self.subs:
            self.subs = {i: subtitle_image(d_["sub"], L.sub_px, self.sub_maxw)}
        sub = self.subs[i]
        _blend(arr, sub, self.sub_cx - sub.width / 2, L.sub_bottom - sub.height, f)
        # characters
        thinking = d_["thought"] is not None and T >= d_["thought_t"]
        head = None
        who = d_["who"]
        for c in self.shown:
            speaking = c is who
            if speaking:
                pose = c.pose_for(i, d_["sub"], thinking, d_["pose"]); self.last_pose[c] = pose
                mouth = 0 if thinking else mouth_level(d_["talk"], T)
            else:
                pose = self.last_pose.get(c, c.cycle[0]); mouth = 0
            im = c.image(pose, mouth, L.char_h, dim=not speaking and who is not None)
            pw, ph = im.size
            left = self.side[c] == "left"
            if L.name == "shorts" and len(self.shown) == 1:
                px = (FW - pw) // 2
            else:
                px = L.char_margin if left else FW - L.char_margin - pw
            py = L.char_bottom - ph
            prev_who = self.lines[i - 1]["who"] if i > 0 else None
            if speaking and (i == 0 or prev_who is not who):           # a little pop when the speaker changes
                pop = 0.92 + 0.08 * ease((T - self.starts[i]) / 0.18)
                if pop < 0.999:
                    im = im.resize((max(1, int(pw * pop)), max(1, int(ph * pop))), Image.LANCZOS)
                    px += (pw - im.width) // 2; py += ph - im.height
            _blend(arr, im, px, py)
            if speaking: head = (px, py, im.width, im.height, left)
        if thinking and head:                            # thought: dots rise from the head, then the bubble pops
            q = T - d_["thought_t"]
            px, py, pw, ph, left = head
            sgn = 1 if left else -1
            hx, hy = px + pw * (0.62 if left else 0.38), py + ph * 0.04
            dimg = Image.fromarray(arr); dd = ImageDraw.Draw(dimg)
            for n, (dx, dy, r_) in enumerate(((4, -2, 2.5), (10, -8, 3.5), (18, -15, 4.5))):
                if q >= n * 0.05:
                    x_, y_ = hx + sgn * dx * L.char_h / 300, hy + dy * L.char_h / 300; r_ *= L.char_h / 300
                    dd.ellipse([x_ - r_, y_ - r_, x_ + r_, y_ + r_], fill=RED)
            arr = np.asarray(dimg).copy()
            _, text = G.split_sound(d_["thought"])
            bub = G.thought_bubble(text, 44 if L.name == "landscape" else 52)
            qb = q - 0.15
            s_ = 0 if qb < 0 else 1.15 * ease(qb / 0.12) if qb < 0.12 else 1.15 - 0.15 * ease((qb - 0.12) / 0.14)
            if s_ > 0.05:
                spr = bub.resize((max(1, int(bub.width * s_)), max(1, int(bub.height * s_))), Image.BILINEAR)
                ax, ay = hx + sgn * 18 * L.char_h / 300, hy - 19 * L.char_h / 300
                bx = ax - 30 * s_ if left else ax - spr.width + 30 * s_
                bx = min(max(10, bx), FW - 10 - spr.width); by = max(10, ay - spr.height)
                _blend(arr, spr, bx, by)
        # interjections from the top-right corner (a list = several, each under the one before)
        pile = [(txt.lstrip(">"), T - t0) for txt, t0 in zip(d_["inter"], d_["inter_t"]) if T >= t0]
        if pile:
            ny = getattr(painter, "interject_y", None) if L.name == "landscape" else None
            ny = ny(k) if ny else None
            yy = ny if ny is not None else L.interject_at[1]
            bubbles = [G.interject_bubble(txt, 40 if L.name == "landscape" else 46) for txt, _ in pile]
            limit = 880 if L.name == "landscape" else FH // 2
            while len(bubbles) > 1 and yy + sum(b.height - 4 for b in bubbles) > limit:   # oldest scroll away
                bubbles.pop(0); pile.pop(0)
            for nb, (txt, q) in zip(bubbles, pile):
                s_ = 1.08 * ease(q / 0.14) if q < 0.14 else (1.08 - 0.08 * ease((q - 0.14) / 0.12) if q < 0.26 else 1.0)
                if s_ > 0.05:
                    spr = nb if s_ == 1.0 else nb.resize((max(1, int(nb.width * s_)), max(1, int(nb.height * s_))), Image.BILINEAR)
                    _blend(arr, spr, max(10, L.interject_at[0] - spr.width), yy)
                yy += nb.height - 4
        arr[FH - 4:, :] = (30, 30, 30); arr[FH - 4:, :int(FW * T / self.total)] = RED   # progress bar
        return arr


# ---------------------------------------------------------------- the one call

def make_video(SCENES, out_mp4, cast=None, layout="landscape", build_dir=None, mode=None, music=None,
               backend="ffmpeg", crf=20, show_speaker=None):
    """Render SCENES to out_mp4.
    cast     a Character or a list of them (the first one speaks untagged sentences); None = voice only.
    layout   "landscape" (1920x1080) or "shorts" (1080x1920).
    mode     None = video; "preview" = one PNG per scene; "steps" = one PNG per sentence (in build_dir).
             --preview / --steps on the command line do the same.
    music    background beat on/off (default yapreel.config.MUSIC).
    backend  "ffmpeg" (default, any OS) or "videomaker" (Windows tool in extras/videomaker).
    show_speaker  False = the cast only speaks, no character pictures or thought bubbles (default config.SHOW_SPEAKER)."""
    if hasattr(sys.stdout, "reconfigure"):
        try: sys.stdout.reconfigure(encoding="utf-8")
        except Exception: pass
    cast = [] if cast is None else (list(cast) if isinstance(cast, (list, tuple)) else [cast])
    L = LAYOUTS[layout] if isinstance(layout, str) else layout
    mode = mode or ("preview" if "--preview" in sys.argv else "steps" if "--steps" in sys.argv else None)
    out_mp4 = os.path.abspath(out_mp4)
    build = build_dir or os.path.join(os.path.dirname(out_mp4), "build_" + os.path.splitext(os.path.basename(out_mp4))[0])
    os.makedirs(build, exist_ok=True)
    lines = []
    for si, (painter, sents) in enumerate(SCENES):
        for k, x in enumerate(sents):
            d = norm_line(x); d.update(si=si, painter=painter, last=(k == len(sents) - 1)); lines.append(d)
    if not lines: raise SystemExit("the script has no sentences")
    _resolve(lines, cast)
    _speech(lines, build)
    nar, total = _narration(lines, build, config.MUSIC if music is None else music)
    print("  %d sentences, %d:%02d" % (len(lines), int(total) // 60, int(total) % 60), flush=True)
    with open(os.path.join(build, "chapters.txt"), "w", encoding="utf-8") as f:   # scene start times
        for i, d in enumerate(lines):
            if i == 0 or lines[i - 1]["si"] != d["si"]:
                f.write("%02d:%02d  %s\n" % (int(d["start"]) // 60, int(d["start"]) % 60, d["sub"]))
    r = Renderer(lines, total, cast, L, show_speaker)
    if mode == "preview":
        for si in range(len(SCENES)):
            a, s0, s1 = r.scene_bounds(si)
            T = min(s1 - 0.05, r.starts[a + r.count[si] - 1] + config.WIN + 0.3)
            Image.fromarray(r.frame(T)).save(os.path.join(build, "preview_%02d.png" % si))
        print("  preview:", os.path.join(build, "preview_NN.png")); return None
    if mode == "steps":
        for i, d in enumerate(lines):
            end = r.starts[i + 1] if i + 1 < len(lines) else total
            T = d["thought_t"] + 0.5 if d["thought_t"] else min(end - 0.05, r.starts[i] + config.WIN + 1.6)
            Image.fromarray(r.frame(T)).save(os.path.join(build, "step_%03d.png" % i))
        print("  steps:", os.path.join(build, "step_NNN.png")); return None
    wr = export.writer(out_mp4, L.size, FPS, nar, backend=backend, crf=crf)
    nf = int(math.ceil(total * FPS)); t0 = time.time()
    for fno in range(nf):
        wr.write(r.frame(fno / FPS))
        if fno % 60 == 0:
            el = time.time() - t0; left = el / max(fno, 1) * (nf - fno)
            print("\r  frames %d%%  (about %ds left)   " % (fno * 100 // nf, left), end="", flush=True)
    wr.close()
    print("\r  frames 100%                         ", flush=True)
    print("  done:", out_mp4, "%.1f MB" % (os.path.getsize(out_mp4) / 1e6), flush=True)
    return out_mp4
