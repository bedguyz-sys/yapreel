---
name: yapreel
description: Make a short talking-character video (MP4 with voice, subtitles and a moving mouth) from a topic or a script with the yapreel Python package. Use when the user asks for a short, a shorts video, an explainer clip, a character video or a "video about X" and yapreel is installed or this repository is open.
---

# yapreel: topic → script → MP4

yapreel turns a Python list of scenes and sentences into a video: each sentence is spoken (free edge-tts voices by
default), shown as a subtitle, and lip-synced by a PNG character. You write one `.py` script and run it.

## Workflow

1. **Check the install.** `python -c "import yapreel"`; if it fails, `pip install -e <repo>` (or `pip install yapreel`).
   ffmpeg comes with `imageio-ffmpeg`; nothing else to install. The voice needs internet the first time
   (sentences are cached in `~/.cache/yapreel/tts`).
2. **Pick the format.** `layout="shorts"` (1080×1920, under 60 s: about 8–14 sentences) or `"landscape"`
   (1920×1080). Ask only if the user gave no hint; default to shorts.
3. **Pick the cast.** Use the user's character folder if they have one, else the sample robot
   `<repo>/assets/sample_char` ("Pip"). For a dialogue, add a second `Character` from the same folder with
   `hue_shift` and another voice (see Script below). Never use characters, logos or voices the user does not own.
4. **Write the script** in a new file next to the user's work (e.g. `my_short.py`), not inside the package.
   - 2–5 scenes; each scene = one picture (`scenes.*`) + 2–4 spoken sentences.
   - Sentences short and spoken-style (one breath, about 8–25 Korean syllables or 4–14 English words).
   - First sentence hooks, last sentence wraps up or calls to action.
   - Picture text is short (titles under ~12 characters in shorts); the sentences carry the detail.
5. **Check the pictures before rendering:** `python my_short.py --preview` writes one PNG per scene into
   `build_my_short/`. Look at them (Read the PNGs) and fix text that overflows or overlaps.
   `--steps` writes one PNG per sentence if you need to check timing-dependent pictures.
6. **Render:** `python my_short.py` → `my_short.mp4` (about 20 s of rendering per 15 s of video).
   Confirm the file exists and report its length and size. Send it to the user if you can send files.

## Script

```python
import yapreel as yr
from yapreel import scenes as s, line

pip = yr.Character("assets/sample_char")                       # voice from character.json
bee = yr.Character("assets/sample_char", name="Bee", hue_shift=-150,
                   voice=yr.Voice(name="ko-KR-SunHiNeural", rate="+8%"))

SCENES = [
    (s.big([[("Hello, ", s.WHITE), ("yapreel", s.RED)]], sub="subtitle under the words"), [
        "[Pip] First sentence.",                               # [Name] picks the speaker; untagged = first cast member
        "[Bee] Second sentence.",
        line("Shown subtitle", say="spoken text if different", who="Pip",
             thought="(hit)inner thought 😅", interject="someone cuts in!"),
    ]),
]
yr.make_video(SCENES, "my_short.mp4", cast=[pip, bee], layout="shorts")
```

Sentence options (all optional, via `line(...)`):
- `say` — text to speak when it should differ from the subtitle (numbers, English words read in Korean, etc.).
- `who` — speaker name, same as the `[Name] ` prefix.
- `thought` — round bubble with the speaker's inner thought (not spoken). Prefix a sound: `(pop)`, `(hit)`, `(sad)`, `(yawn)`, `(ding)`.
- `interject` — grey chat bubble from the top-right (not spoken). Start it with `>` to show it after the sentence.
- `pose` — force a pose (`idle`, `point`, `think`, `happy`, `surprised` for the sample robot).
- `yr.wav_clip("clip.wav")` as `say` plays a recorded file instead of a synthetic voice.
- `"@en Hello!"` — a whole sentence in English, read by the English voice (`Character(voice_en=...)`, else
  `yr.config.EN_VOICE`). Prefer this to English words inside a Korean sentence; `yr.config.EN_MIX = True` splices
  such words in but can sound choppy, so leave it off unless the user asks.

## Scene pictures (`yapreel.scenes`)

Colours: `s.WHITE`, `s.GRAY`, `s.DIM`, `s.RED` (the accent; `yr.set_theme(accent=(r,g,b))` changes it).
`tag` is the small accent label ("STEP 1"), `title` the heading. `at` = list of sentence indexes at which each item
appears (default: spread over the scene's sentences).

| call | shows |
|---|---|
| `s.big(lines, sub=None)` | big centred words; `lines=[[(text, colour), ...], ...]` |
| `s.bullets(tag, title, [(main, detail), ...], hi=None, check=False)` | list; `hi` index in accent colour, `check` = tick boxes |
| `s.flow(tag, title, [(name, detail, colour_or_None), ...], caption=None)` | boxes joined by arrows |
| `s.terminal(tag, title, [(text, colour), ...])` | terminal window; a line starting with `"> "` is typed |
| `s.chat(tag, title, user, answer=None, bot_name="AI")` | user bubble, then an answer typed out |
| `s.cards(tag, title, [(num, name, detail), ...])` | up to 3 cards; `\n` in detail for a 2nd line |
| `s.bars(tag, title, [(name, value, label), ...], total_label)` | bar chart, largest in accent colour |
| `s.facts(tag, title, [(key, value), ...], foot=None)` | key/value rows; numeric values count up |
| `s.shot(tag, title, "shot.png", notes=(...))` | a real screenshot with notes |
| `s.gallery(...)`, `s.zoom(...)`, `s.theme(...)`, `s.image(path)` | screenshot sets, zoom steps, light/dark pair, full picture |

In shorts each scene's content box is cut out and enlarged, so keep 3–4 items per scene at most.

## Voices

- Korean: `ko-KR-InJoonNeural` (male), `ko-KR-SunHiNeural` (female). English: `en-US-GuyNeural`, `en-US-JennyNeural`.
  `edge-tts --list-voices` lists all. `rate="+10%"`, `pitch="+0Hz"`.
- Typecast (paid) only if the user asks and sets `TYPECAST_API_KEY` themselves; never put a key in a file.
- A word read wrongly: `yr.config.PRONOUNCE["GPU"] = "지피유"` before `make_video`.

## No character on screen

`make_video(..., show_speaker=False)` keeps the voices but draws no character or thought bubble — use it when the
slides or footage already show the speaker, or the user wants a voice-over only. `cast=None` also works (default voice).

## Don'ts

- Don't edit files inside the `yapreel/` package to fit one video; pass options instead.
- Don't add music, fonts, logos or pictures the user has no right to use. `make_video(..., music=False)` turns the built-in beat off.
- Don't publish or upload the video; hand the file to the user.
