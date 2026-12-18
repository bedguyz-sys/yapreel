# Two characters talking back and forth (landscape 1920x1080). Run: python examples/duet.py
# Both come from the same picture folder: the second one is recoloured (hue_shift) and gets another voice.
import os, yapreel as tr
from yapreel import scenes as s, line

here = os.path.dirname(os.path.abspath(__file__))
folder = os.path.join(here, "..", "assets", "sample_char")
pip = tr.Character(folder)                                                   # voice from character.json
bee = tr.Character(folder, name="Bee", hue_shift=-150,
                   voice=tr.Voice(name="ko-KR-SunHiNeural", rate="+8%"))

SCENES = [
    (s.big([[("Pip", s.WHITE), (" & ", s.GRAY), ("Bee", s.RED)]], sub="둘이 주고받는 영상"), [
        "[Pip] 안녕! 오늘은 둘이 같이 해 볼까?",
        "[Bee] 좋아! 근데 우리 좀 닮지 않았어?",
        line("색만 바꿨어. 그림 폴더 하나로 둘이 나온 거야.", who="Pip", thought="(hit)들켰다 😅"),
    ]),
    (s.terminal("STEP 1", "설치는 한 줄", [("> pip install -e .", s.WHITE), ("Successfully installed yapreel", s.GRAY)]), [
        "[Bee] 설치는 어떻게 해?",
        "[Pip] 저장소 폴더에서 pip 한 줄이면 끝!",
    ]),
    (s.cards("STEP 2", "대본 쓰는 법", [("01", "말할 사람", "[Pip] 문장"), ("02", "속마음", "thought=..."),
                                         ("03", "끼어들기", "interject=...")]), [
        "[Pip] 문장 앞에 이름표를 붙이면 그 캐릭터가 말해.",
        line("속마음은 말풍선, 끼어드는 말은 오른쪽 위에서 나와.", who="Bee", interject="나도 끼어들 수 있지!"),
        "[Pip] 이제 직접 만들어 봐!",
    ]),
]

tr.make_video(SCENES, os.path.join(here, "duet.mp4"), cast=[pip, bee])
