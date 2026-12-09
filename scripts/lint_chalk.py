#!/usr/bin/env python3
"""Quality gate for a chalkboard lyric project.

Usage: lint_chalk.py --project <dir>
Checks project.json against the rules in SKILL.md and the window lyrics in
assets/window_lyrics.txt. Exit code 0 only when there are 0 errors.
"""
import argparse, json, os, re, sys

def norm_words(text):
    text = text.lower()
    text = re.sub(r"[^\w\s']", " ", text)
    return [w for w in text.split() if w]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    a = ap.parse_args()
    errs, warns = [], []
    pj_path = os.path.join(a.project, "project.json")
    try:
        proj = json.load(open(pj_path, encoding="utf-8"))
    except Exception as e:
        print(f"FAIL: project.json unreadable: {e}")
        sys.exit(1)
    dur = float(proj.get("duration", 0))
    if not (25 <= dur <= 65):
        errs.append(f"duration {dur}s outside 25 to 65s")
    lines = proj.get("lines", [])
    if len(lines) < 4:
        errs.append(f"only {len(lines)} lines, need at least 4")
    colors = set()
    doodles = 0
    prev_end = 0.0
    sung = []
    for i, line in enumerate(lines):
        if line["start"] < prev_end - 0.01:
            errs.append(f"line {i} overlaps previous line")
        if line["start"] - prev_end > 2.5 and i > 0:
            errs.append(f"gap before line {i} is {line['start'] - prev_end:.2f}s, over 2.5s")
        prev_end = line["end"]
        text = " ".join(w["t"] for w in line["words"])
        if len(text) > 42:
            errs.append(f"line {i} is {len(text)} chars, over 42: {text[:30]}...")
        colors.add(line.get("color", "white"))
        if line.get("doodle", "none") != "none":
            doodles += 1
        for w in line["words"]:
            if not (line["start"] - 0.01 <= w["start"] <= w["end"] <= line["end"] + 0.01):
                errs.append(f"line {i} word '{w['t']}' timing outside its line")
            sung.append(w["t"])
    if len(colors) < 4:
        errs.append(f"only {len(colors)} chalk colors used, need at least 4")
    if lines and doodles / len(lines) < 0.4:
        errs.append(f"doodles on {doodles}/{len(lines)} lines, need at least 40 percent")
    wl_path = os.path.join(a.project, "assets", "window_lyrics.txt")
    if not os.path.exists(wl_path):
        errs.append("assets/window_lyrics.txt missing, cannot verify lyrics")
    else:
        official = norm_words(open(wl_path, encoding="utf-8").read())
        mine = norm_words(" ".join(sung))
        if official != mine:
            errs.append("sung words do not match window lyrics verbatim (order or words differ)")
    for e in errs:
        print("ERROR:", e)
    for w_ in warns:
        print("WARN:", w_)
    if errs:
        print(f"QUALITY GATE FAILED: {len(errs)} errors")
        sys.exit(1)
    print(f"ALL QUALITY GATES PASSED: 0 errors | lines={len(lines)} colors={len(colors)} doodles={doodles} duration={dur}s")

if __name__ == "__main__":
    main()
