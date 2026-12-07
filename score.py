"""《以马内利来临歌》四声部转谱（来自 song.jpeg）。

记法：音名+八度:时值（四分音符 = 1，附点二分 = 3，全音符 = 4，八分 = 0.5），
省略时值即为 1。小节之间用 | 分隔；第一个小节是一拍的弱起，
第 19 小节（附点二分）与弱起合成完整小节，最后两小节是“阿们”。
"""

TEMPO = 72  # 四分音符每分钟

# 重复出现的小节
_M2 = {
    "S": "A4 C5 B4 A4",
    "A": "G4:3 F#4",
    "T": "E4:2 D4 C4",
    "B": "C3 A2 B2 D3",
}
_M5 = {
    "S": "A4 F#4 E4 D4",
    "A": "E4 C4 B3 B3",
    "T": "A3:2 G3 F#3",
    "B": "C3 A2 B2 B2",
}

MEASURES = [
    # 0 弱起：以
    {"S": "E4", "A": "E4", "T": "G3", "B": "E3"},
    # 1 马内利,恳
    {"S": "G4 B4 B4 B4", "A": "E4 B3 D4 G4", "T": "B3 F#3 G3 D4", "B": "E3 D3 B2 G2"},
    # 2 求 降
    _M2,
    # 3 临, 救
    {"S": "G4:3 A4", "A": "D4:3 D4", "T": "B3:3 F#3", "B": "G3:3 D3"},
    # 4 赎解放 以
    {"S": "B4 G4 E4 G4", "A": "D4 D4 C4 D4", "T": "G3 G3 G3 B3", "B": "G2 B2 C3 B2"},
    # 5 色 列民
    _M5,
    # 6 沧（八分音符在内声部）
    {"S": "E4:3 A4", "A": "B3:3 E4:0.5 D4:0.5", "T": "G3:3 A3", "B": "E3:3 C3:0.5 B2:0.5"},
    # 7 落异邦,寂
    {"S": "A4 E4 E4 F#4", "A": "C4 A3 E4 D#4", "T": "A3 C4 B3 A3", "B": "A2 A3 G3 F#3"},
    # 8 寞 伤
    {"S": "G4:2 F#4 E4", "A": "E4 D4:2 C#4", "T": "G3:2 A3 G3", "B": "E3 B2 A2 A2"},
    # 9 心, 引
    {"S": "D4:3 G4", "A": "D4:3 B3", "T": "F#3:3 G3", "B": "D3:3 E3"},
    # 10 颈渴望神
    {"S": "A4 B4 B4 B4", "A": "D4 D4 D4 G4", "T": "F#3 F#3 G3 D4", "B": "D3 B2 G2 B2"},
    # 11 子 降
    _M2,
    # 12 临。（副歌）欢
    {"S": "G4:3 D5", "A": "G4:3 G4", "T": "B3:3 B3", "B": "G2:3 G3"},
    # 13 欣! 欢
    {"S": "D5:3 B4", "A": "F#4:3 G4", "T": "A3:3 E4", "B": "D3:3 E3"},
    # 14 欣! 以
    {"S": "B4:3 B4", "A": "F#4:3 G4", "T": "D4:3 E4", "B": "B2:3 E3"},
    # 15 色 列
    _M2,
    # 16 民, 以
    {"S": "G4:3 A4", "A": "G4:3 F#4", "T": "B3:3 D4", "B": "E3:3 D3"},
    # 17 马内利定
    {"S": "B4 G4 E4 G4", "A": "G4 D4 C4 E4", "T": "D4 G3 G3 B3", "B": "G2 B2 C3 B2"},
    # 18 要 降
    _M5,
    # 19 临!
    {"S": "E4:3", "A": "B3:3", "T": "G3:3", "B": "E3:3"},
    # 20-21 阿们
    {"S": "E4:4", "A": "C4:4", "T": "G3:4", "B": "A2:4"},
    {"S": "E4:4", "A": "B3:4", "T": "G3:4", "B": "E3:4"},
]

VOICES = ["S", "A", "T", "B"]
_STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi_number(name):
    pitch, octave = name[:-1], int(name[-1])
    n = _STEPS[pitch[0]] + pitch.count("#") - pitch.count("b")
    return 12 * (octave + 1) + n


def parse(token):
    name, _, dur = token.partition(":")
    return midi_number(name), float(dur) if dur else 1.0


def expected_beats(i):
    if i == 0:
        return 1
    if i == 19:
        return 3
    return 4


def voice_notes(voice):
    """返回 [(起始拍, 时值拍, midi 音高)]，并校验每小节拍数。"""
    notes, t = [], 0.0
    for i, m in enumerate(MEASURES):
        total = 0.0
        for tok in m[voice].split():
            pitch, dur = parse(tok)
            notes.append((t + total, dur, pitch))
            total += dur
        if total != expected_beats(i):
            raise ValueError(f"{voice} 声部第 {i} 小节拍数 {total} ≠ {expected_beats(i)}")
        t += total
    return notes


if __name__ == "__main__":
    for v in VOICES:
        ns = voice_notes(v)
        print(v, len(ns), "notes,", ns[-1][0] + ns[-1][1], "beats")
