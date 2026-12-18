# Your first video: a robot reads your script as a vertical short (1080x1920). Run: python examples/hello.py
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
