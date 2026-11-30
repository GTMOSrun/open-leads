#!/usr/bin/env python3
"""Make assets/demo.gif and assets/social-preview.png from the demo's real output. Needs Chrome and ffmpeg; set CHROME if
Chrome isn't in the usual place."""
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAC = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CHROME = os.environ.get("CHROME") or (MAC if Path(MAC).exists() else shutil.which("google-chrome") or shutil.which("chromium"))
COLORS = {"1": "font-weight:700;color:#fff", "2": "color:#8d8577", "31": "color:#ff7b72", "32": "color:#7ee787", "33": "color:#f2cc60",
          "36": "color:#79c0ff", "32;1": "color:#7ee787;font-weight:700"}
COMMAND = "python3 leads.py demo"


def painted(text):
    return re.sub(r"\033\[([\d;]+)m(.*?)\033\[0m", lambda m: f'<span style="{COLORS[m[1]]}">{m[2]}</span>',
                  html.escape(text, quote=False), flags=re.S)


def shot(page, width, height, to, folder):
    f = Path(folder, "page.html")
    f.write_text(page, encoding="utf-8")
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--window-size={width},{height}", f"--screenshot={to}", f.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def terminal(body):
    return ('<meta charset="utf-8"><body style="margin:0;background:#12110F;color:#F0EAE0"><pre style="margin:0;padding:30px 34px;'
            f'font:18.5px/1.5 Menlo,Consolas,monospace">{body}</pre>')


def main():
    if not CHROME or not shutil.which("ffmpeg"):
        sys.exit("needs Chrome and ffmpeg")
    out = subprocess.run([sys.executable, "leads.py", "demo"], cwd=ROOT, env={**os.environ, "FORCE_COLOR": "1"}, check=True,
                         capture_output=True, text=True, encoding="utf-8").stdout
    lines = [painted(l) for l in re.sub(r"(\033\[1m)\n", r"\n\1", out).rstrip().split("\n")]
    prompt = '<span style="color:#F0763A">$</span> '
    frames = [(prompt + COMMAND[:n] + "▋", 0.07) for n in range(0, len(COMMAND) + 1, 2)] + [(prompt + COMMAND, 0.5)]
    for n, line in enumerate(lines, 1):
        if line.strip():
            pause = 0.75 if "drop<" in line else 0.6 if "keep " in line else 1.2 if "candidates" in line else 0.35
            frames.append((prompt + COMMAND + "\n" + "\n".join(lines[:n]), pause))
    frames[-1] = (frames[-1][0], 3)
    with tempfile.TemporaryDirectory() as d:
        listing = []
        for i, (body, seconds) in enumerate(frames):
            shot(terminal(body), 1200, 800, Path(d, f"{i:03}.png"), d)
            listing.append(f"file '{i:03}.png'\nduration {seconds}")
        Path(d, "list.txt").write_text("\n".join(listing) + f"\nfile '{len(frames) - 1:03}.png'\n")
        (ROOT / "assets").mkdir(exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", Path(d, "list.txt"), "-vf",
                        "fps=15,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=none",
                        ROOT / "assets" / "demo.gif"], check=True)
        slice_ = "\n".join(l for l in lines if "keep " in l or "drop<" in l or "candidates" in l).replace("\n\n", "\n")
        shot('<meta charset="utf-8"><body style="margin:0;background:#FBF8F2;color:#1B1916"><div style="width:1280px;height:640px;'
             'box-sizing:border-box;padding:52px 64px;overflow:hidden">'
             '<div style="font:700 66px/1.05 Georgia,serif">open-leads</div>'
             '<div style="font:30px/1.3 Georgia,serif;margin:14px 0 26px">Free, open-source alternative to Clay for buying-signal research</div>'
             '<pre style="margin:0;background:#12110F;color:#F0EAE0;padding:22px 26px;border-radius:10px;font:15.5px/1.6 Menlo,Consolas,monospace">'
             f'{slice_}</pre><div style="font:16px Georgia,serif;color:#6F675C;margin-top:12px">Demo run. Every company shown is invented.</div></div>',
             1280, 640, ROOT / "assets" / "social-preview.png", d)


if __name__ == "__main__":
    main()
