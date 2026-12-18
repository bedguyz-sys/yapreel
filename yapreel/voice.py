"""Text -> speech WAV (48 kHz stereo) for one sentence.

Engines
  edge      free Microsoft neural voices through the edge-tts package (default; needs internet, no key).
  typecast  optional paid voices (typecast.ai). The API key is read only from the TYPECAST_API_KEY environment
            variable. Set TYPECAST_OFFLINE=1 to refuse any sentence that is not cached yet (no credits spent).

Every downloaded sentence is cached by (engine, voice settings, text) in yapreel.config.CACHE_DIR, so moving
or re-rendering sentences never downloads (or pays for) them again. `speed` changes the tempo afterwards with
WSOLA (pitch kept), so it is free too.

A sentence can start with an emotion preset for Typecast, e.g. "{happy:1.2}Hello" (other engines drop it)."""
import asyncio, hashlib, json, os, re, shutil, time, urllib.error, urllib.request, wave
import numpy as np
from . import config, export


class Voice:
    def __init__(self, engine="edge", name="ko-KR-SunHiNeural", rate="+10%", pitch="+0Hz", speed=1.0,
                 voice_id=None, model="ssfm-v30", tempo=1.0, semitones=0, emotion="smart", language="kor"):
        self.engine, self.name, self.rate, self.pitch, self.speed = engine, name, rate, pitch, speed
        self.voice_id, self.model, self.tempo, self.semitones = voice_id, model, tempo, semitones
        self.emotion, self.language = emotion, language

    @classmethod
    def from_dict(cls, d):
        return cls(**(d or {}))

    def key(self, text):
        if self.engine == "typecast":
            parts = ("typecast", self.voice_id, self.model, self.tempo, self.semitones, self.language, text)
        else:
            parts = ("edge", self.name, self.rate, self.pitch, text)
        return hashlib.sha1("|".join(map(str, parts)).encode("utf-8")).hexdigest()[:20]


def split_emotion(text):
    """'{happy:1.2}text' -> ('happy:1.2', 'text'); no preset -> (None, text)"""
    m = re.match(r"\{(\w+(?::[\d.]+)?)\}", text)
    return (m.group(1), text[m.end():]) if m else (None, text)


def spoken(text):
    for a, b in config.PRONOUNCE.items():
        text = text.replace(a, b)
    return text


# ---------------------------------------------------------------- engines (write the raw file into the cache)

def _edge(text, v, mp3):
    import edge_tts
    last = None
    for attempt in range(4):
        try:
            asyncio.run(edge_tts.Communicate(text, v.name, rate=v.rate, pitch=v.pitch).save(mp3))
            if os.path.getsize(mp3) > 1000:
                return
        except Exception as e:                      # network hiccups: try again
            last = e
        time.sleep(2)
    raise RuntimeError("edge-tts failed for %r: %s" % (text, last))


def _typecast(text, v, emo, wav):
    key = os.environ.get("TYPECAST_API_KEY")
    if not key:
        raise RuntimeError("engine 'typecast' needs the TYPECAST_API_KEY environment variable")
    if os.environ.get("TYPECAST_OFFLINE"):
        raise RuntimeError("Typecast cache miss with TYPECAST_OFFLINE set: " + text)
    emo = emo or v.emotion
    if emo == "smart":
        prompt = {"emotion_type": "smart"}
    else:
        e, _, k = emo.partition(":")
        prompt = {"emotion_type": "preset", "emotion_preset": e, "emotion_intensity": float(k or 1)}
    body = {"voice_id": v.voice_id, "text": text, "model": v.model, "language": v.language, "prompt": prompt,
            "output": {"volume": 100, "audio_pitch": v.semitones, "audio_tempo": v.tempo, "audio_format": "wav"}}
    req = urllib.request.Request("https://api.typecast.ai/v1/text-to-speech", json.dumps(body).encode(),
                                 {"X-API-KEY": key, "Content-Type": "application/json"})
    for attempt in range(3):
        try:
            data = urllib.request.urlopen(req, timeout=120).read()
            open(wav, "wb").write(data); return
        except urllib.error.HTTPError as e:
            if e.code < 500: raise RuntimeError("Typecast HTTP %d: %s" % (e.code, e.read()[:300]))
        except urllib.error.URLError:
            pass
        time.sleep(3)
    raise RuntimeError("Typecast failed for %r" % text)


# ---------------------------------------------------------------- audio helpers

def read_wav(path):
    """16-bit wav -> (float mono array, rate)"""
    with wave.open(path) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
    if ch > 1: a = a.reshape(-1, ch).mean(axis=1)
    return a, sr


def to_out(a, sr):
    """float mono at rate sr -> 16-bit bytes at config.SR with config.CH channels"""
    SR, CH = config.SR, config.CH
    if sr != SR:
        a = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a)
    a = np.clip(a, -32768, 32767).astype(np.int16)
    return np.repeat(a[:, None], CH, axis=1).tobytes()


def write_wav(path, data):
    with wave.open(path, "wb") as w:
        w.setnchannels(config.CH); w.setsampwidth(2); w.setframerate(config.SR); w.writeframes(data)


def time_stretch(a, sr, speed):
    """WSOLA: shorter by `speed` (>1 = faster), same pitch. a = float mono."""
    if abs(speed - 1.0) < 1e-3 or len(a) < sr // 5: return a
    L0 = len(a)
    N = int(sr * 0.040); Hs = N // 2; Ha = Hs * speed; tol = int(sr * 0.010)
    win = np.hanning(N).astype(np.float32)
    a = np.concatenate([np.zeros(tol, np.float32), a.astype(np.float32), np.zeros(N + tol * 2 + int(Ha) + 2, np.float32)])
    nout = int((len(a) - N - 2 * tol) / speed)
    out = np.zeros(nout + N, np.float32); norm = np.zeros(nout + N, np.float32)
    prev = tol; k = 0
    while True:
        o = k * Hs
        if o + N > len(out): break
        nominal = tol + int(round(k * Ha))
        if nominal + N + tol >= len(a): break
        if k == 0:
            best = nominal
        else:
            target = a[prev + Hs: prev + Hs + N]           # natural continuation of the last frame
            lo = nominal - tol
            c = np.correlate(a[lo: lo + N + 2 * tol], target, mode="valid")
            best = lo + int(np.argmax(c))
        out[o:o + N] += a[best:best + N] * win; norm[o:o + N] += win
        prev = best; k += 1
    norm[norm < 1e-3] = 1.0
    return (out / norm)[:int(L0 / speed)]


EN_PREFIX = "@en "
EN_WORDS = re.compile(r"[A-Za-z][A-Za-z0-9.'+-]*(?:[ ][A-Za-z][A-Za-z0-9.'+-]*)*")


def english_voice(v_en):
    """the voice for English: the given one, else config.EN_VOICE"""
    if isinstance(v_en, Voice): return v_en
    ev = config.EN_VOICE
    return ev if isinstance(ev, Voice) else Voice.from_dict(ev)


def _trim_quiet(a, sr, keep=0.03):
    loud = np.abs(a) > 600
    if not loud.any(): return a
    i0, i1 = int(np.argmax(loud)), len(a) - int(np.argmax(loud[::-1]))
    k = int(keep * sr); return a[max(0, i0 - k):min(len(a), i1 + k)]


def synth_mixed(text, v, v_en, out_wav):
    """config.EN_MIX: the English words of a sentence by v_en, the rest by v, spliced into one wav.
    Every piece is cached like a normal sentence. Returns the number of pieces downloaded."""
    emo, text = split_emotion(text)
    parts, pos = [], 0
    for m in EN_WORDS.finditer(text):
        if m.start() > pos: parts.append((False, text[pos:m.start()]))
        parts.append((True, m.group(0))); pos = m.end()
    if pos < len(text): parts.append((False, text[pos:]))
    out, SR, fresh = [], config.SR, 0
    tmp = out_wav + ".part.wav"
    for en, seg in parts:
        if not re.search(r"\w", seg):                       # bare punctuation: a short pause
            if out: out.append(np.zeros(int((0.12 if seg.strip() else 0.02) * SR), np.float32))
            continue
        pv = v_en if en else v
        fresh += synth(("{%s}" % emo if emo and not en else "") + seg.strip(), pv, tmp)
        a, sr = read_wav(tmp)
        out += [_trim_quiet(a, sr), np.zeros(int(0.025 * sr), np.float32)]
    if os.path.exists(tmp): os.remove(tmp)
    a = np.concatenate(out) if out else np.zeros(SR // 10, np.float32)
    write_wav(out_wav, to_out(a, SR))
    return fresh


def synth_line(say, v, v_en, out_wav):
    """one script sentence: "@en ..." -> English voice; with config.EN_MIX, English words spliced in."""
    if say.startswith(EN_PREFIX):
        return synth(say[len(EN_PREFIX):], english_voice(v_en), out_wav)
    if config.EN_MIX and EN_WORDS.search(split_emotion(spoken(say))[1]):
        return synth_mixed(spoken(say), v, english_voice(v_en), out_wav)
    return synth(say, v, out_wav)


def synth(text, v, out_wav, log=None):
    """one sentence -> out_wav (config.SR, config.CH). Returns True if it had to be downloaded."""
    emo, text = split_emotion(text)
    text = spoken(text)
    cache = os.path.join(config.CACHE_DIR, "tts"); os.makedirs(cache, exist_ok=True)
    key = v.key(text if v.engine != "typecast" else "%s|%s" % (emo or v.emotion, text))
    raw = os.path.join(cache, key + (".wav" if v.engine == "typecast" else ".mp3"))
    fresh = False
    if not (os.path.exists(raw) and os.path.getsize(raw) > 1000):
        tmp = raw + ".part"
        if v.engine == "typecast": _typecast(text, v, emo, tmp)
        elif v.engine == "edge": _edge(text, v, tmp)
        else: raise ValueError("unknown voice engine: %r" % v.engine)
        os.replace(tmp, raw); fresh = True
        with open(raw + ".txt", "w", encoding="utf-8") as f: f.write(text)
    if raw.endswith(".wav"):
        a, sr = read_wav(raw)
    else:
        tmpw = out_wav + ".dec.wav"
        export.decode_audio(raw, tmpw)
        a, sr = read_wav(tmpw); os.remove(tmpw)
    a = time_stretch(a, sr, v.speed)
    write_wav(out_wav, to_out(a, sr))
    return fresh
