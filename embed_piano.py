"""把 4 个单声部琴声压缩后以 base64 内嵌进 index.html（可重复运行）。

“合奏”和“带伴奏”不再单独内嵌，由页面在浏览器里把这 4 轨按音量混音得到。

用法：python3 build.py && python3 embed_piano.py
"""

import base64
import os
import re
import shutil
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(HERE, "index.html")
BACKUP = os.path.join(HERE, "index.orig.html")
WORK = os.path.join(HERE, "output", "work")

# 页面里的 key → build.py 生成的文件名
SOURCES = {
    "S": "01_女高音_Soprano", "A": "02_女低音_Alto",
    "T": "03_男高音_Tenor", "B": "04_男低音_Bass",
}
BITRATE = 32000  # 单声道 AAC；单声部钢琴在这个码率下足够清楚
BEGIN, END = "/* PIANO_FILES_BEGIN */", "/* PIANO_FILES_END */"


def encode(wav, tmp):
    m4a = os.path.join(tmp, "x.m4a")
    subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", str(BITRATE), "-c", "1", wav, m4a], check=True)
    with open(m4a, "rb") as f:
        return base64.b64encode(f.read()).decode()


def main():
    if not os.path.exists(BACKUP):
        shutil.copy2(HTML, BACKUP)
        print("已备份原页面到", BACKUP)

    with tempfile.TemporaryDirectory() as tmp:
        lines = [f"    {k}: 'data:audio/mp4;base64,{encode(os.path.join(WORK, n + '.wav'), tmp)}',"
                 for k, n in SOURCES.items()]
    block = f"{BEGIN}\n  const PIANO_FILES = {{\n" + "\n".join(lines) + f"\n  }};\n  {END}"

    with open(HTML, encoding="utf-8") as f:
        html = f.read()
    if BEGIN in html:
        html = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), lambda _: block, html, count=1, flags=re.S)
    else:
        m = re.search(r"^  const IMAGE_FILE = .*$", html, flags=re.M)
        assert m, "找不到 IMAGE_FILE 那一行"
        html = html[:m.end()] + "\n  " + block + html[m.end():]
    with open(HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✓ 已内嵌 {len(SOURCES)} 个琴声音频，index.html = {os.path.getsize(HTML) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
