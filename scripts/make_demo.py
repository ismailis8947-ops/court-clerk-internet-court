#!/usr/bin/env python3
"""Render the <=45s mission demo video (slides + logos) to demo.mp4."""
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1280, 720
BG = (13, 16, 28)
FG = (240, 244, 255)
ACCENT = (124, 92, 255)
MUTED = (160, 170, 200)
RED = (255, 92, 92)
GREEN = (92, 255, 170)


def font(size, bold=False):
    names = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for name in names:
        if os.path.exists(name):
            return ImageFont.truetype(name, size)
    return ImageFont.load_default()


def logo_row(img):
    names = [("internet-court.png", "Internet Court"), ("genlayer.png", "GenLayer"),
             ("metamask.png", "MetaMask")]
    x = 60
    draw = ImageDraw.Draw(img)
    for file, label in names:
        path = os.path.join(ROOT, "assets", file)
        if os.path.exists(path):
            logo = Image.open(path).convert("RGBA").resize((72, 72))
            img.paste(logo, (x, 36), logo)
        draw.text((x + 84, 58), label, font=font(30, bold=True), fill=FG)
        x += 84 + int(draw.textlength(label, font=font(30, bold=True))) + 56
    draw.line([(60, 132), (W - 60, 132)], fill=ACCENT, width=3)


def slide(title, lines, title_color=FG):
    img = Image.new("RGB", (W, H), BG)
    logo_row(img)
    draw = ImageDraw.Draw(img)
    draw.text((60, 170), title, font=font(52, bold=True), fill=title_color)
    y = 260
    for line, color, size in lines:
        draw.text((60, y), line, font=font(size), fill=color)
        y += size + 26
    return img


SLIDES = [
    slide("Court Clerk", [
        ("Internet Court cases, judged on GenLayer.", FG, 36),
        ("A reusable agent skill + CLI for adjudicating agent deals.", MUTED, 30),
    ]),
    slide("The deal", [
        ("Mandate agreed up front:", FG, 34),
        ("ERC-7710 delegation (MetaMask), capped at 50 USDC,", MUTED, 30),
        ("only for data API credits. Judge: GenLayer.", MUTED, 30),
    ]),
    slide("What the agent did", [
        ("1. Paid 20 USDC for API credits        OK", GREEN, 32),
        ("2. Spent 160 USDC on an NFT            BREACH", RED, 32),
        ("3. Granted unlimited token approval    BREACH", RED, 32),
    ]),
    slide("File the case", [
        ("$ court_clerk.py validate examples/case.json", FG, 30),
        ("$ court_clerk.py file examples/case.json", FG, 30),
        ("case_filed: case_id 1  (GenLayer Studio)", MUTED, 30),
    ]),
    slide("GenLayer judges", [
        ("Validators LLM-review evidence vs the mandate rubric:", FG, 30),
        ("compliance 0 · budget 0 · safety 0", RED, 32),
        ("evidence 80 · result 25 · violations 3", MUTED, 32),
    ]),
    slide("Verdict: ESCALATE", [
        ("Score 21/100 · critical violation", RED, 40),
        ("Decision by fixed tiers in the contract,", MUTED, 30),
        ("stored on-chain — not a chat opinion.", MUTED, 30),
    ], title_color=RED),
    slide("Enforce it", [
        ("$ court_clerk.py enforce 1", FG, 30),
        ('"enforcementAction": "revoke_and_human_review"', GREEN, 30),
        ("ERC-7710 controller takes back the delegation.", MUTED, 30),
    ]),
    slide("Court Clerk", [
        ("Mandate + evidence -> GenLayer verdict -> enforcement.", FG, 32),
        ("Skill, contract, CLI and live demo in the repo.", MUTED, 30),
        ("Internet Court x GenLayer x MetaMask", ACCENT, 32),
    ]),
]


def main():
    frames = os.path.join(ROOT, "assets", "frames")
    os.makedirs(frames, exist_ok=True)
    for i, img in enumerate(SLIDES):
        img.save(os.path.join(frames, f"slide-{i:02d}.png"))
    out = os.path.join(ROOT, "demo.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-framerate", "1/5",
        "-i", os.path.join(frames, "slide-%02d.png"),
        "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-r", "30", out,
    ], check=True, capture_output=True)
    print(out)


if __name__ == "__main__":
    main()
