#!/usr/bin/env python3
"""Render a chalkboard lyric video from a project.json with PIL + FFmpeg.

Board model: lines are grouped into boards of at most 3 lines. Each board
fades in with an eraser wipe. Words appear at their start time with a quick
chalk write-in. The currently sung word gets a squiggle underline and full
brightness. Earlier boards are erased before the next board starts.

Usage:
  render_chalk.py --project <dir> [--out <file.mp4>] [--fps 30] [--width 540] [--height 960]
project.json fields: title, artist, audio, duration, font, lines[]
  line: {start, end, color, doodle, words:[{t, start, end}]}
  doodle: one of music_note, star, heart, arrow, spiral, flower, sun, none
"""
import argparse, json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PALETTE = {
    "white": (245, 242, 232), "yellow": (255, 224, 102), "pink": (255, 159, 178),
    "sky": (142, 208, 255), "mint": (155, 242, 192), "peach": (255, 195, 143),
    "lavender": (211, 184, 255),
}
BOARD_BG = (24, 28, 25)

def chalk_layer(size, draw_fn):
    """Draw on a layer, then grain it so strokes look like chalk."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    draw_fn(d)
    a = np.asarray(layer.split()[3]).astype(np.float32)
    noise = np.random.default_rng(7).random(a.shape).astype(np.float32)
    a = a * (0.72 + 0.28 * noise)
    out = layer.copy()
    out.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    return out

def make_board_bg(w, h, seed=3):
    rng = np.random.default_rng(seed)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[:] = BOARD_BG
    base += rng.normal(0, 4.0, (h, w, 1))
    yy, xx = np.mgrid[0:h, 0:w]
    vig = 1.0 - 0.22 * (((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / 2
    base *= vig[..., None]
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    # faint erased chalk smudges
    sm = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sm)
    r = random.Random(11)
    for _ in range(26):
        x, y = r.uniform(0, w), r.uniform(0, h)
        rw, rh = r.uniform(60, 220), r.uniform(14, 40)
        ds.ellipse([x, y, x + rw, y + rh], fill=(230, 230, 220, r.randint(4, 10)))
    img.alpha_composite(sm.filter(ImageFilter.GaussianBlur(9)))
    # wooden frame
    d = ImageDraw.Draw(img)
    fw = max(8, w // 42)
    d.rectangle([0, 0, w - 1, h - 1], outline=(112, 78, 46, 255), width=fw)
    d.rectangle([fw, fw, w - 1 - fw, h - 1 - fw], outline=(70, 52, 32, 255), width=2)
    return img

def squiggle(d, x, y, length, color, width=4, amp=3, wl=14):
    pts = []
    n = max(6, int(length / wl * 6))
    for i in range(n + 1):
        px = x + length * i / n
        py = y + amp * math.sin(i / n * math.pi * (length / wl))
        pts.append((px, py))
    d.line(pts, fill=color + (235,), width=width, joint="curve")

def doodle_points(kind, cx, cy, s):
    """Return list of polylines (each a list of xy points) for a doodle."""
    if kind == "star":
        pts = []
        for i in range(11):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = s if i % 2 == 0 else s * 0.45
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        return [pts]
    if kind == "heart":
        pts = []
        for i in range(41):
            t = 2 * math.pi * i / 40
            x = 16 * math.sin(t) ** 3
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((cx + x * s / 16, cy - y * s / 16))
        return [pts]
    if kind == "spiral":
        pts = []
        for i in range(61):
            t = 3.6 * math.pi * i / 60
            rad = s * i / 60
            pts.append((cx + rad * math.cos(t), cy + rad * math.sin(t)))
        return [pts]
    if kind == "sun":
        lines = [[(cx + s * 1.25 * math.cos(a), cy + s * 1.25 * math.sin(a)),
                  (cx + s * 1.7 * math.cos(a), cy + s * 1.7 * math.sin(a))]
                 for a in [k * math.pi / 4 for k in range(8)]]
        circ = [(cx + s * math.cos(2 * math.pi * i / 30), cy + s * math.sin(2 * math.pi * i / 30)) for i in range(31)]
        return [circ] + lines
    if kind == "flower":
        lines = []
        for k in range(6):
            a = k * math.pi / 3
            px, py = cx + s * 0.62 * math.cos(a), cy + s * 0.62 * math.sin(a)
            petal = [(px + s * 0.42 * math.cos(a + 2 * math.pi * i / 16 - math.pi / 2),
                      py + s * 0.42 * math.sin(a + 2 * math.pi * i / 16 - math.pi / 2)) for i in range(17)]
            lines.append(petal)
        circ = [(cx + s * 0.3 * math.cos(2 * math.pi * i / 20), cy + s * 0.3 * math.sin(2 * math.pi * i / 20)) for i in range(21)]
        return [circ] + lines
    if kind == "arrow":
        return [[(cx - s, cy + s * 0.5), (cx + s * 0.6, cy - s * 0.4)],
                [(cx + s * 0.6, cy - s * 0.4), (cx + s * 0.1, cy - s * 0.35)],
                [(cx + s * 0.6, cy - s * 0.4), (cx + s * 0.55, cy + s * 0.15)]]
    if kind == "music_note":
        head = [(cx - s * 0.35 + s * 0.42 * math.cos(2 * math.pi * i / 20),
                 cy + s * 0.45 + s * 0.32 * math.sin(2 * math.pi * i / 20)) for i in range(21)]
        return [head,
                [(cx + s * 0.05, cy + s * 0.42), (cx + s * 0.05, cy - s * 0.75)],
                [(cx + s * 0.05, cy - s * 0.75), (cx + s * 0.62, cy - s * 0.52)]]
    return []

def draw_partial(d, polylines, progress, color, width=4):
    for pts in polylines:
        if len(pts) < 2:
            continue
        total = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        budget = total * progress
        out = [pts[0]]
        for i in range(len(pts) - 1):
            seg = math.dist(pts[i], pts[i + 1])
            if budget >= seg:
                out.append(pts[i + 1]); budget -= seg
            else:
                f = budget / seg if seg else 0
                out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f,
                            pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f))
                break
        if len(out) > 1:
            d.line(out, fill=color + (240,), width=width, joint="curve")

class Renderer:
    def __init__(self, proj, width, height, fps):
        self.p = proj
        self.w, self.h, self.fps = width, height, fps
        self.font_path = proj["font"]
        self.bg = make_board_bg(width, height)
        self.title_font = ImageFont.truetype(self.font_path, int(height * 0.052))
        self.artist_font = ImageFont.truetype(self.font_path, int(height * 0.032))
        self.base_line_size = int(height * proj.get("line_font_scale", 0.046))
        self.line_font = ImageFont.truetype(self.font_path, self.base_line_size)
        self.word_spacing = proj.get("word_spacing", 1.4)
        self.font_cache = {self.base_line_size: self.line_font}
        # group lines into boards of 3
        self.boards = []
        lines = proj["lines"]
        for i in range(0, len(lines), 3):
            self.boards.append(lines[i:i + 3])
        self.cache = {}

    def word_width(self, text, font):
        return font.getlength(text)

    def font_at(self, size):
        if size not in self.font_cache:
            self.font_cache[size] = ImageFont.truetype(self.font_path, size)
        return self.font_cache[size]

    def line_layout(self, line):
        """Return (items, total width, font), shrinking the font if the line
        is too wide for the board (full width scripts such as Japanese)."""
        size = self.base_line_size
        while size > 16:
            font = self.font_at(size)
            space = self.word_width(" ", font) * self.word_spacing
            items, total = [], 0.0
            for wd in line["words"]:
                ww = self.word_width(wd["t"], font)
                items.append((wd, total, ww))
                total += ww + space
            total -= space
            if total <= self.w * 0.94:
                return items, total, font
            size = int(size * 0.92)
        return items, total, font

    def text_layer(self, key, draw_fn, size=None):
        if key not in self.cache:
            self.cache[key] = chalk_layer(size or (self.w, self.h), draw_fn)
        return self.cache[key]

    def frame(self, t):
        img = self.bg.copy()
        w, h = self.w, self.h
        # title block
        title_p = min(1.0, t / 0.9)
        if title_p > 0:
            txt = self.p["title"]
            tw = self.word_width(txt, self.title_font)
            sub = self.p.get("artist", "")
            layer = self.text_layer("title", lambda d: (
                d.text(((w - tw) / 2, h * 0.055), txt, font=self.title_font, fill=PALETTE["white"] + (255,)),
                d.text(((w - self.word_width(sub, self.artist_font)) / 2, h * 0.125), sub,
                       font=self.artist_font, fill=PALETTE["yellow"] + (255,)) if sub else None))
            if title_p < 1.0:
                layer = layer.crop((0, 0, int(w * title_p), h))
                img.alpha_composite(layer, (0, 0))
                # paste cropped properly
                img = self.bg.copy()
                img.alpha_composite(layer, (0, 0))
            else:
                img.alpha_composite(layer, (0, 0))
        # find active board
        board, board_start = None, 0.0
        acc = []
        for b in self.boards:
            if b[0]["start"] - 0.35 <= t:
                board, board_start = b, b[0]["start"]
        if board is None:
            return img.convert("RGB")
        fade = min(1.0, max(0.0, (t - (board_start - 0.35)) / 0.35))
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        y = h * 0.24
        for li, line in enumerate(board):
            if t < line["start"] - 0.05:
                break
            color = PALETTE.get(line.get("color", "white"), PALETTE["white"])
            items, total, font = self.line_layout(line)
            x0 = (w - total) / 2
            lh = h * 0.115
            def draw_line(d, items=items, x0=x0, y=y, color=color, line=line, t=t, font=font):
                for wd, off, ww in items:
                    if t < wd["start"]:
                        continue
                    appear = min(1.0, (t - wd["start"]) / 0.13)
                    active = wd["start"] <= t <= wd["end"] + 0.12
                    alpha = 255 if active else int(205 + 50 * appear) - (0 if active else 55)
                    d.text((x0 + off, y), wd["t"], font=font, fill=color + (max(90, min(255, alpha)),))
                    if active:
                        squiggle(d, x0 + off, y + font.size * 1.45, ww, color, width=4)
            layer.alpha_composite(chalk_layer((w, h), draw_line))
            # doodle in the free space at the right of the line, drawn
            # progressively over the line duration
            kind = line.get("doodle", "none")
            remaining = (w - max(10, w // 42)) - (x0 + total)
            if kind != "none" and remaining > 54:
                cx = x0 + total + remaining / 2
                cy = y + lh * 0.36
                ds = min(self.h * 0.030, remaining * 0.30)
                prog = min(1.0, max(0.0, (t - line["start"]) / max(0.6, (line["end"] - line["start"]) * 0.7)))
                def draw_d(d, kind=kind, cx=cx, cy=cy, prog=prog, color=color, ds=ds):
                    draw_partial(d, doodle_points(kind, cx, cy, ds), prog, color, width=4)
                layer.alpha_composite(chalk_layer((w, h), draw_d))
            y += lh
        if fade < 1.0:
            layer.putalpha(Image.eval(layer.split()[3], lambda a: int(a * fade)))
        img.alpha_composite(layer, (0, 0))
        return img.convert("RGB")

    def render(self, out_path):
        dur = float(self.p["duration"])
        n = int(dur * self.fps)
        cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{self.w}x{self.h}", "-r", str(self.fps), "-i", "-",
               "-i", self.p["audio"], "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "160k",
               "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
               "-shortest", out_path]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
        for i in range(n):
            frame = self.frame(i / self.fps)
            proc.stdin.write(frame.tobytes())
            if i % 150 == 0:
                print(f"frame {i}/{n}", flush=True)
        proc.stdin.close()
        proc.wait()
        if proc.returncode != 0:
            raise SystemExit("ffmpeg failed")
        print(f"done -> {out_path}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--height", type=int, default=960)
    a = ap.parse_args()
    with open(os.path.join(a.project, "project.json"), encoding="utf-8") as f:
        proj = json.load(f)
    proj["audio"] = os.path.join(a.project, proj["audio"]) if not os.path.isabs(proj["audio"]) else proj["audio"]
    out = a.out or os.path.join(a.project, "chalk_video.mp4")
    Renderer(proj, a.width, a.height, a.fps).render(out)

if __name__ == "__main__":
    main()
