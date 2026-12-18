# Third-party software

yapreel's own code, the sample character, the sounds and the background beat are all made in this repository
(MIT, see LICENSE). Nothing below is copied into this repository: pip downloads it when you install yapreel.

| Package | Used for | License |
|---|---|---|
| Pillow | drawing every frame | MIT-CMU (HPND) |
| NumPy | audio, compositing | BSD-3-Clause (+ bundled 0BSD, MIT, Zlib, CC0) |
| opencv-python-headless | zoom, resizing, reading video for GIFs | Apache-2.0 (OpenCV) / MIT (packaging) |
| imageio-ffmpeg | finds or ships an `ffmpeg` binary for MP4 encoding | BSD-2-Clause; the ffmpeg binary it downloads is a **GPL-3.0** build (with libx264) |
| edge-tts | free Microsoft neural voices | **LGPL-3.0-only AND MIT** (older releases: GPL-3.0) |
| aiohttp, aiosignal, frozenlist, multidict, propcache, yarl | edge-tts network stack | Apache-2.0 (aiohttp: Apache-2.0 AND MIT) |
| aiohappyeyeballs | 〃 | PSF-2.0 |
| attrs, tabulate | 〃 | MIT |
| certifi | 〃 | MPL-2.0 |
| idna | 〃 | BSD-3-Clause |
| typing_extensions | 〃 | PSF-2.0 |

Versions checked: a fresh `pip install` on 2026-12-17 (Pillow 13.0, NumPy 2.5, opencv-python-headless 5.1, imageio-ffmpeg 0.8.2, edge-tts 7.4.2).

Because edge-tts and the ffmpeg binary are (L)GPL, they are **only declared as dependencies** and never vendored here;
yapreel calls ffmpeg as a separate program. If you redistribute a bundle that includes them (an installer, a frozen
exe), follow their licenses.

Services: the edge-tts voices come from Microsoft's online text-to-speech service; the optional Typecast engine is a
paid service with its own terms. Check them before using generated voices commercially.

Fonts are not included; yapreel uses fonts already installed on your computer (Malgun Gothic, Apple SD Gothic Neo,
Noto Sans CJK, Nanum Gothic, ...), under their own licenses.

`extras/videomaker` uses only Windows' built-in Windows.Media APIs (.NET SDK, MIT).
