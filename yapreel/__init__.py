"""yapreel: write a script, get a video where a character says it (with subtitles, voice and a moving mouth).

    from yapreel import make_video, Character, scenes as s
    pip = Character("assets/sample_char")
    SCENES = [(s.big([[("Hello!", s.RED)]]), ["안녕하세요!", "대본만 쓰면 영상이 나와요."])]
    make_video(SCENES, "hello.mp4", cast=pip, layout="shorts")
"""
from . import config, scenes
from .config import set_theme
from .character import Character
from .voice import Voice
from .render import make_video, line, wav_clip, LAYOUTS, Layout
from .gags import add_thoughts, add_interjections

__version__ = "0.1.0"
__all__ = ["make_video", "Character", "Voice", "line", "wav_clip", "scenes", "config", "set_theme",
           "add_thoughts", "add_interjections", "LAYOUTS", "Layout"]
