# yapreel

**Write a script, get a short where a character says it. (An AI can write the script too.)**
**대본만 쓰면 캐릭터가 말하는 쇼츠가 나와요. (대본은 AI가 써도 돼요.)**

<p>
  <img src="docs/demo_shorts.gif" height="420" alt="vertical short made by examples/hello.py">
  <img src="docs/demo_duet.gif" height="236" alt="two characters talking, made by examples/duet.py">
</p>

*Both clips above were made by the two example scripts in this repo, nothing edited by hand.*

[English](#english) · [한국어](#한국어)

---

## English

yapreel turns a Python list of sentences into a finished MP4:

- **slides** that animate in step with the narration (big words, bullets, flow, terminal, chat, cards, bars, facts, screenshots, zoom),
- a **free neural voice** for every sentence (Microsoft voices through [edge-tts](https://github.com/rany2/edge-tts), no key),
- **subtitles**, and a **character** beside them whose **mouth follows the voice** (closed / half / open) and whose pose changes with the words,
- **thought bubbles** and **interjections** (variety-show style, with little sounds), a quiet background beat,
- **landscape (1920x1080)** or **vertical shorts (1080x1920)**.

Frames are drawn with Pillow/NumPy and encoded with ffmpeg (shipped by the `imageio-ffmpeg` pip package, so there is nothing else to install).

### Install

```bash
git clone <this repo> yapreel && cd yapreel
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e .
python examples/hello.py                           # -> examples/hello.mp4
python examples/duet.py                            # -> examples/duet.mp4
```

Needs Python 3.9+ and internet (for the voice). For Korean text on Linux install a Korean font, e.g. `sudo apt install fonts-noto-cjk`
(Windows: Malgun Gothic and macOS: Apple SD Gothic Neo are found automatically).

### Your first video (examples/hello.py)

```python
import os, yapreel as tr
from yapreel import scenes as s
here = os.path.dirname(os.path.abspath(__file__))
pip = tr.Character(os.path.join(here, "..", "assets", "sample_char"))
SCENES = [
    (s.big([[("Hello, ", s.WHITE), ("yapreel", s.RED)]], sub="대본만 쓰면 영상이 나와요"),
     ["안녕하세요! 저는 예시 로봇 핍이에요.", "대본만 쓰면 제가 이렇게 말해 드려요."]),
    (s.bullets("HOW", "만드는 법", [("대본 쓰기", "문장을 목록에 적고"), ("실행", "python hello.py")]),
     ["문장을 목록에 적고 실행하면", "이런 쇼츠가 나와요. 진짜 쉽죠?!"]),
]
tr.make_video(SCENES, os.path.join(here, "hello.mp4"), cast=pip, layout="shorts")
```

`SCENES` is a list of `(slide, sentences)`. Each sentence is spoken, shown as a subtitle, and moves the slide one step on.

### Writing scripts

| You write | What happens |
|---|---|
| `"Hello!"` | subtitle + spoken |
| `("Hello!", "헬로!")` | subtitle, but the voice reads the second text |
| `"[Bee] Hi Pip"` | the character tagged `Bee` says it (duets) |
| `line("...", who="Bee", thought="(hit)oops 😅")` | a thought bubble pops from the speaker's head (sound: pop / hit / sad / yawn / none) |
| `line("...", interject="Wait!")` | someone off-screen cuts in from the top-right corner (`">Wait!"` = after the line) |
| `line("...", pose="happy")` | force a pose |
| `("...", tr.wav_clip("clip.wav"))` | play a recorded sound instead of a voice |
| `"{happy:1.2}..."` | emotion preset (Typecast voices only) |

Run with `--preview` (one PNG per slide) or `--steps` (one PNG per sentence) to check the look in seconds before rendering.

Slides (`yapreel.scenes`): `big`, `bullets`, `flow`, `terminal`, `chat`, `cards`, `bars`, `facts`, `image`, `shot`, `gallery`, `zoom`, `theme`.
Each takes `art=` for moving pictures (see the `a_*` helpers) and `at=[...]` to choose which sentence reveals which item.

### Your own character

A character is just a folder of transparent PNGs:

```
my_char/
  character.json      # name, voice, pose rules (optional)
  idle_0.png  idle_1.png  idle_2.png      # mouth closed / half / open
  point_0.png point_1.png point_2.png     # as many poses as you like
```

```json
{ "name": "Pip",
  "voice": {"engine": "edge", "name": "ko-KR-InJoonNeural", "rate": "+12%"},
  "cycle": ["idle", "point"], "thinking": "think",
  "keywords": {"happy": ["hello", "안녕"], "surprised": ["?!", "wow"]} }
```

Swap the folder and you have a different character. `Character(folder, hue_shift=-150, name="Bee")` recolours one for a quick twin.
The sample robot in `assets/sample_char` is drawn by `tools/make_sample_char.py` (PIL only), so you can see how the 3 mouths line up.
Any `edge-tts` voice works (`edge-tts --list-voices`), e.g. `en-US-AriaNeural`.

<img src="docs/sample_char_poses.png" width="600" alt="the sample robot Pip: idle, point, think, happy, surprised">

### Write the script with Claude Code (or any AI)

The script is plain Python, so an AI coding assistant can write it for you. Open this folder in [Claude Code](https://claude.com/claude-code) and ask, for example:

> Read README.md and examples/duet.py. Write `examples/my_video.py`: a 40-second vertical short where Pip explains
> how a password manager works, 4 slides (big, bullets, flow, cards), 2-3 short sentences per slide, one thought bubble.
> Run it with `--steps`, look at the PNGs, fix anything that overlaps, then render the MP4.

Short sentences (under ~25 Korean characters / 12 English words) read best as subtitles.

**Claude Code skill.** This repository ships a skill at [`.claude/skills/yapreel/SKILL.md`](.claude/skills/yapreel/SKILL.md):
open the folder in Claude Code and just say "make a 30-second short about drinking water" — it writes the script,
checks the `--preview` pictures and renders the MP4. To use it in every project, install the package
(`pip install -e .`) and copy the skill folder:

```bash
mkdir -p ~/.claude/skills && cp -r .claude/skills/yapreel ~/.claude/skills/          # macOS / Linux / Git Bash
# PowerShell: Copy-Item -Recurse .claude\skills\yapreel $HOME\.claude\skills\
```

### Options

- `layout="landscape" | "shorts"`, `music=False`, `backend="ffmpeg" | "videomaker"`, `crf=20`.
- **English lines**: a sentence starting with `"@en "` is read by an English voice (the subtitle drops the marker).
  The voice is the character's `voice_en` (`Character(..., voice_en=Voice(name="en-US-GuyNeural"))` or `"voice_en"` in
  `character.json`), else `yapreel.config.EN_VOICE` (free `en-US-JennyNeural`). For Typecast use your own voice ID with
  `Voice(engine="typecast", voice_id="tc_...", language="eng")`.
- `yapreel.config.EN_MIX = True` (experimental, off by default): English words inside a Korean sentence are read by
  the English voice and spliced in. The joins can sound choppy; `"@en "` for whole sentences sounds better.
- `make_video(..., show_speaker=False)` or `yapreel.config.SHOW_SPEAKER = False`: the cast only speaks; no character
  pictures or thought bubbles are drawn (useful when your slide or footage already shows the speaker).
- `yapreel.set_theme(accent=(60, 140, 255))`, `yapreel.config.LOGO = "my_logo.png"`, `yapreel.config.PRONOUNCE = {"GUI": "구이"}`.
- Fonts: `yapreel.config.FONT_REGULAR / FONT_BOLD / FONT_MONO` or `YAPREEL_FONT*` environment variables.
- Voice cache: `~/.cache/yapreel` (`YAPREEL_CACHE`). A sentence is downloaded once; `Voice(speed=1.1)` speeds it up afterwards with the pitch kept.
- **Typecast** (optional, paid): `Voice(engine="typecast", voice_id="tc_...", model="ssfm-v30")`, key only from the `TYPECAST_API_KEY` environment variable; `TYPECAST_OFFLINE=1` never spends credits.
- **Windows only, optional**: `extras/videomaker` encodes with Windows' built-in encoder instead of ffmpeg.

### License

MIT (see [LICENSE](LICENSE)). Third-party packages are installed by pip and keep their own licenses: see [THIRD_PARTY.md](THIRD_PARTY.md).
The Microsoft voices used through edge-tts are an online service; check its terms before publishing videos commercially.

---

## 한국어

yapreel은 파이썬 문장 목록을 받아 완성된 MP4를 만들어요.

- 내레이션에 맞춰 움직이는 **슬라이드**(큰 글씨, 목록, 흐름도, 터미널, 채팅, 카드, 막대그래프, 스크린샷, 확대)
- 문장마다 **무료 신경망 음성**(edge-tts로 Microsoft 음성, 키 필요 없음)
- **자막**과 그 옆의 **캐릭터**: 목소리 크기에 맞춰 **입이 3단계로 움직이고**, 말에 따라 포즈가 바뀜
- **속마음 말풍선**과 **끼어들기**(예능 자막처럼, 효과음 포함), 잔잔한 배경 비트
- **가로(1920×1080)** 또는 **세로 쇼츠(1080×1920)**

### 설치

```bash
git clone <이 저장소> yapreel && cd yapreel
python -m venv .venv && .venv\Scripts\activate     # 맥·리눅스: . .venv/bin/activate
pip install -e .
python examples/hello.py                           # -> examples/hello.mp4 (쇼츠)
python examples/duet.py                            # -> examples/duet.mp4 (둘이 주고받기)
```

파이썬 3.9 이상, 인터넷(음성용)이 필요해요. ffmpeg는 pip 패키지(imageio-ffmpeg)에 들어 있어 따로 설치하지 않아도 돼요.
한국어 폰트는 윈도우(맑은 고딕)·맥(Apple SD 산돌고딕 Neo)에서 자동으로 찾고, 리눅스는 `sudo apt install fonts-noto-cjk`로 설치하면 돼요.

### 대본 쓰는 법

`SCENES = [(슬라이드, [문장, ...]), ...]` 목록 하나가 영상 하나예요. 문장 하나가 음성 하나, 자막 하나, 슬라이드 한 걸음이에요.

| 이렇게 쓰면 | 이렇게 돼요 |
|---|---|
| `"안녕하세요!"` | 자막 + 음성 |
| `("GUI 화면", "구이 화면")` | 자막은 앞, 읽기는 뒤 |
| `"[Bee] 안녕 Pip"` | 이름표 `Bee` 캐릭터가 말함(둘이 대화) |
| `line("...", thought="(hit)들켰다 😅")` | 말하는 캐릭터 머리 위로 속마음 말풍선 |
| `line("...", interject="잠깐!")` | 오른쪽 위에서 끼어드는 말(`">잠깐!"`은 말이 끝난 뒤) |
| `line("...", pose="happy")` | 포즈 직접 지정 |

| `"@en Hello!"` | 영어 목소리로 읽음(자막엔 `@en` 안 보임) |

`--preview`(슬라이드마다 PNG 1장), `--steps`(문장마다 PNG 1장)로 몇 초 만에 모양을 먼저 볼 수 있어요.

### 영어 문장과 화자 숨기기

- **영어 문장**: `"@en "`으로 시작하는 문장은 영어 목소리로 읽어요. 목소리는 캐릭터의 `voice_en`
  (`Character(..., voice_en=Voice(name="en-US-GuyNeural"))` 또는 `character.json`의 `"voice_en"`)을 쓰고,
  없으면 `yapreel.config.EN_VOICE`(무료 `en-US-JennyNeural`)를 써요. Typecast를 쓰려면 본인 음성 ID로
  `Voice(engine="typecast", voice_id="tc_...", language="eng")`를 넣으세요.
- **섞어 읽기(시험 기능)**: `yapreel.config.EN_MIX = True`이면 한국어 문장 속 영어 단어만 영어 목소리로 끼워 넣어요.
  이어 붙인 곳이 어색할 수 있어 기본은 꺼져 있어요. 문장 전체를 `"@en "`으로 쓰는 편이 자연스러워요.
- **화자 숨기기**: `make_video(..., show_speaker=False)` 또는 `yapreel.config.SHOW_SPEAKER = False`이면 목소리만 나오고
  캐릭터 그림과 속마음 말풍선은 그리지 않아요. 화면에 이미 말하는 사람이 있을 때 겹치지 않게 쓰면 돼요.

### 내 캐릭터 넣기

캐릭터는 투명 PNG 폴더 하나예요. `포즈_0.png`(입 닫힘), `포즈_1.png`(살짝), `포즈_2.png`(열림)를 포즈마다 넣고,
`character.json`에 이름·목소리·포즈 규칙을 적으면 끝. 폴더만 갈아 끼우면 다른 캐릭터가 돼요.
예시 로봇(`assets/sample_char`)은 `tools/make_sample_char.py`가 PIL로 그린 거라 입 3단계를 어떻게 맞추는지 그대로 볼 수 있어요.

### Claude Code로 대본 쓰기

대본이 그냥 파이썬이라 AI 코딩 도우미가 대신 써 줄 수 있어요. 이 폴더를 [Claude Code](https://claude.com/claude-code)로 열고 이렇게 말해 보세요.

> README.md와 examples/duet.py를 읽고 `examples/my_video.py`를 만들어 줘. 핍이 비밀번호 관리자가 뭔지 설명하는
> 40초 세로 쇼츠, 슬라이드 4장(big, bullets, flow, cards), 장마다 짧은 문장 2~3개, 속마음 말풍선 하나.
> `--steps`로 돌려서 PNG를 보고 겹치는 데를 고친 다음 MP4까지 만들어 줘.

자막은 짧을수록(한 문장 25자 안팎) 읽기 좋아요.

**Claude Code 스킬.** 저장소에 스킬([`.claude/skills/yapreel/SKILL.md`](.claude/skills/yapreel/SKILL.md))이 들어 있어요.
이 폴더를 Claude Code로 열고 "물 마시기 주제로 30초 쇼츠 만들어 줘"라고만 하면 대본 작성 → `--preview` 그림 확인 →
MP4 렌더까지 해 줘요. 다른 프로젝트에서도 쓰려면 패키지를 설치(`pip install -e .`)하고 스킬 폴더
`.claude/skills/yapreel`을 `~/.claude/skills/`에 복사하세요(명령은 위 영어 부분과 같아요).

### 라이선스

MIT. pip으로 설치되는 다른 패키지는 각자의 라이선스를 따라요([THIRD_PARTY.md](THIRD_PARTY.md)).
edge-tts로 쓰는 Microsoft 음성은 온라인 서비스라, 영상을 상업적으로 쓰기 전에 그 약관을 확인하세요.
