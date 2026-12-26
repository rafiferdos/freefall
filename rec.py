"""Runs each command for real, keeps its output, and draws the text as a video. Long waits are cut to 1.5 s."""
import os, subprocess, time, re
from PIL import Image, ImageDraw, ImageFont
T = r"D:\dev\sandbox\ten"; PY = T + r"\freefall\.venv\Scripts\python.exe"
W, H, FS, LH, FPS = 1280, 720, 18, 24, 10
F = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", FS); COLS = 124; ROWS = (H - 30) // LH
def env(d, tgt): return {**os.environ, "PYTHONPATH": d + r"\src", "CARGO_TARGET_DIR": T + "\\" + tgt, "CARGO_TERM_COLOR": "never", "PYTHONIOENCODING": "utf8"}
A, B = T + r"\ff-before", T + r"\freefall"
def n(s): return ("note", s)
def c(where, shown, args, sub="", keep=None): return ("cmd", where, shown, args, sub, keep)
PT = ["-m", "pytest", "-q"]
repro = [PY, T + r"\demo\repro.py"]
steps = [
 n("Freefall #2968 / PR #2969: an unquoted answer that starts with a number is refused"),
 n("1. The problem, on main (855d3ee)"),
 c("main", "cat repro.py", ["cmd", "/c", "type", T + r"\demo\repro.py"]),
 c("main", "python repro.py", repro),
 n("2. The PR's new tests, run against main's code: they fail"),
 c("main", "python -m pytest -q tests/test_draw.py", [PY, *PT, "tests/test_draw.py"], "", r"^E  |^FAILED|passed|failed|^[.F]+ "),
 c("main", "cargo test -q -p freefall-lines --lib an_unquoted", ["cargo", "test", "-q", "-p", "freefall-lines", "--lib", "an_unquoted"], r"\clients", r"left|right|test result|panicked"),
 n("3. The same commands with the fix"),
 c("fix", "python repro.py", repro),
 c("fix", "python -m pytest -q tests/test_draw.py tests/test_lines_parity_fixture.py", [PY, *PT, "tests/test_draw.py", "tests/test_lines_parity_fixture.py"]),
 c("fix", "cargo test -q -p freefall-lines", ["cargo", "test", "-q", "-p", "freefall-lines"], r"\clients", r"test result: .* [1-9]\d* passed"),
 n("Done. Places such as `answer 10 20 \"Here\"` still work, and `answer 10 20` is still refused."),
]
buf, frames = [], []
def color(k, s):
    if k == "note": return (240, 200, 90)
    if k == "cmd": return (130, 200, 255)
    if re.search(r"REFUSED|FAILED|^E  |panicked|left:|right:|[1-9]\d* failed", s): return (255, 120, 120)
    if re.search(r"ok\.|passed|\[100%\]", s): return (120, 225, 140)
    return (215, 215, 215)
def snap(sec):
    im = Image.new("RGB", (W, H), (18, 20, 26)); d = ImageDraw.Draw(im)
    for i, (k, s) in enumerate(buf[-ROWS:]): d.text((18, 14 + i * LH), s, font=F, fill=color(k, s))
    frames.append((im, max(1, round(sec * FPS))))
def out(k, s):
    s = s.rstrip().replace("\t", "    ")
    for i in range(0, max(1, len(s)), COLS): buf.append((k, s[i:i + COLS]))
log = []
for st in steps:
    if st[0] == "note":
        out("out", ""); out("note", "# " + st[1]); snap(2.2); log.append("# " + st[1]); continue
    _, where, shown, args, sub, keep = st
    d, tgt = (A, "ff-target-before") if where == "main" else (B, "ff-target")
    p = f"({where}) $ "; buf.append(("cmd", p))
    for i in range(0, len(shown) + 1, 3): buf[-1] = ("cmd", p + shown[:i]); snap(0.1)
    buf[-1] = ("cmd", p + shown); snap(0.3)
    t = time.time(); r = subprocess.run(args, cwd=d + sub, env=env(d, tgt), stdout=subprocess.PIPE, stderr=subprocess.STDOUT); el = time.time() - t
    snap(min(el, 1.5))
    lines = r.stdout.decode("utf8", "replace").replace("\r", "").rstrip().split("\n")
    lines = [l for l in lines if l.strip()]
    if keep:
        k = [l for l in lines if re.search(keep, l)]; cut = len(lines) - len(k); lines = k + ([f"[{cut} other lines of output not shown]"] if cut else [])
    for l in lines: out("out", l); snap(0.15)
    out("out", f"[exit {r.returncode}, {el:.1f} s]"); snap(3.2)
    log += [p + shown, *lines, f"[exit {r.returncode}]"]
snap(3)
open(T + r"\demo\log.txt", "w", encoding="utf8").write("\n".join(log))
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", T + r"\demo\demo.mp4"], stdin=subprocess.PIPE)
for im, k in frames:
    b = im.tobytes()
    for _ in range(k): ff.stdin.write(b)
ff.stdin.close(); print("ffmpeg", ff.wait(), "seconds", sum(k for _, k in frames) / FPS)
