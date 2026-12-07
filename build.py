"""生成各声部 MIDI 与钢琴音频（调用 render.swift + afconvert）。"""

import os
import struct
import subprocess
import sys

from score import TEMPO, VOICES, voice_notes

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
WORK = os.path.join(OUT, "work")
NAMES = {"S": "女高音_Soprano", "A": "女低音_Alto", "T": "男高音_Tenor", "B": "男低音_Bass"}
SEC_PER_BEAT = 60.0 / TEMPO
GAP = 0.04  # 每个音结尾留一点空隙，让同音反复听得清楚
LOUD, SOFT, NORMAL = 112, 42, 88


def mix_notes(velocities):
    """velocities: {声部: 力度}。返回合并后的 [(开始秒, 结束秒, 音高, 力度)]。"""
    notes = []
    for v, vel in velocities.items():
        for start, dur, pitch in voice_notes(v):
            s = start * SEC_PER_BEAT
            notes.append([s, s + dur * SEC_PER_BEAT - GAP, pitch, vel])
    # 不同声部同一音高：同时开始则合并，重叠则截断前一个
    notes.sort(key=lambda n: (n[2], n[0]))
    merged = []
    for n in notes:
        if merged and merged[-1][2] == n[2]:
            prev = merged[-1]
            if abs(prev[0] - n[0]) < 1e-9:
                prev[1], prev[3] = max(prev[1], n[1]), max(prev[3], n[3])
                continue
            if n[0] < prev[1]:
                prev[1] = n[0] - GAP
        merged.append(n)
    return sorted(merged)


def write_events(path, notes):
    with open(path, "w") as f:
        for s, e, p, vel in notes:
            f.write(f"{s:.4f},{e:.4f},{p},{vel}\n")


def vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def write_midi(path, notes):
    tpq = 480
    ticks = lambda sec: round(sec / SEC_PER_BEAT * tpq)
    ev = []
    for s, e, p, vel in notes:
        ev.append((ticks(s), 1, bytes([0x90, p, vel])))
        ev.append((ticks(e), 0, bytes([0x80, p, 0])))
    ev.sort(key=lambda x: (x[0], x[1]))
    tempo = round(60_000_000 / TEMPO)
    data = b"\x00\xff\x51\x03" + tempo.to_bytes(3, "big") + b"\x00\xc0\x00"
    now = 0
    for t, _, msg in ev:
        data += vlq(t - now) + msg
        now = t
    data += b"\x00\xff\x2f\x00"
    with open(path, "wb") as f:
        f.write(b"MThd" + struct.pack(">IHHH", 6, 0, 1, tpq))
        f.write(b"MTrk" + struct.pack(">I", len(data)) + data)


def main():
    os.makedirs(WORK, exist_ok=True)
    jobs = {"00_四部合奏": {v: NORMAL for v in VOICES}}
    for i, v in enumerate(VOICES, 1):
        jobs[f"0{i}_{NAMES[v]}"] = {v: NORMAL + 10}
        jobs[f"1{i}_{NAMES[v].split('_')[0]}_突出"] = {u: (LOUD if u == v else SOFT) for u in VOICES}

    swift = os.path.join(HERE, "render.swift")
    binary = os.path.join(WORK, "render")
    subprocess.run(["swiftc", "-O", swift, "-o", binary], check=True)

    for name, vels in jobs.items():
        notes = mix_notes(vels)
        csv = os.path.join(WORK, name + ".csv")
        wav = os.path.join(WORK, name + ".wav")
        write_events(csv, notes)
        write_midi(os.path.join(OUT, name + ".mid"), notes)
        subprocess.run([binary, csv, wav], check=True)
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "192000",
                        wav, os.path.join(OUT, name + ".m4a")], check=True)
        print("✓", name)


if __name__ == "__main__":
    sys.exit(main())
