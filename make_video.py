#!/usr/bin/env python3
"""Astral Age Sprint - pilot for an 80s New Age space-magic series.

Everything is original and procedural: eight painted shots of a hooded
traveller (indigo hood, glowing eyes, teal cloak, gold crescent clasp,
staff with a cyan orb) drawn with Pillow, plus a synth pad score made
with numpy. No borrowed art, music, characters or footage.

Run:  python3 make_video.py
Needs: Pillow, numpy, ffmpeg on PATH. Writes video.mp4 beside this file.
Deterministic: fixed seeds, so re-runs give the same frames.
"""
import math
import os
import random
import subprocess
import wave

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280
FPS = 12
SHOT_S = 6.0
SHOTS = 8
DUR = SHOT_S * SHOTS            # 48 s
ROOT = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(ROOT, "frames")

# palette - airbrushed 80s New Age poster colours
INDIGO = (24, 16, 72)
DEEP = (8, 6, 34)
MAGENTA = (214, 44, 158)
VIOLET = (110, 54, 220)
CYAN = (54, 220, 235)
TEAL = (10, 128, 138)
GOLD = (250, 198, 74)
PALE = (235, 244, 255)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(w, h, stops):
    """Vertical gradient image from [(pos0..1, colour), ...]."""
    col = np.zeros((h, 3), dtype=np.float32)
    for y in range(h):
        t = y / max(h - 1, 1)
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                f = 0 if p1 == p0 else (t - p0) / (p1 - p0)
                col[y] = [c0[i] + (c1[i] - c0[i]) * f for i in range(3)]
                break
    arr = np.repeat(col[:, None, :], w, axis=1).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def glow(base, cx, cy, r, colour, strength=1.0):
    """Additive radial glow, screen-composited so blacks stay black."""
    layer = Image.new("RGB", base.size, (0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = tuple(int(v * strength) for v in colour)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
    layer = layer.filter(ImageFilter.GaussianBlur(r * 0.55))
    return ImageChops.screen(base, layer)


def nebula(img, seed, colours, blobs=26, alpha=110):
    """Soft airbrushed nebula clouds."""
    rng = random.Random(seed)
    layer = Image.new("RGB", img.size, (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(blobs):
        cx, cy = rng.uniform(-80, W + 80), rng.uniform(-60, H + 60)
        r = rng.uniform(90, 330)
        c = rng.choice(colours)
        c = tuple(int(v * alpha / 255) for v in c)
        d.ellipse([cx - r, cy - r * 0.62, cx + r, cy + r * 0.62], fill=c)
    layer = layer.filter(ImageFilter.GaussianBlur(70))
    return ImageChops.screen(img, layer)


def starfield(img, seed, n=340, twinkle=0.0, t=0.0):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(n):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.choice([1, 1, 1, 2, 2, 3])
        base = rng.randint(120, 255)
        if twinkle:
            base = int(base * (0.72 + 0.28 * math.sin(t * 2.4 + i * 1.7)))
        tint = rng.choice([PALE, PALE, (190, 230, 255), (255, 230, 190)])
        d.ellipse([x - r, y - r, x + r, y + r], fill=tint + (base,))
        if r == 3:  # sparkle cross on the brightest stars
            L = 13
            d.line([x - L, y, x + L, y], fill=tint + (150,), width=2)
            d.line([x, y - L, x, y + L], fill=tint + (150,), width=2)
    return img


def vignette(img, strength=0.42):
    mask = Image.new("L", (W // 4, H // 4), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse([-W // 8, -H // 10, W // 4 + W // 8, H // 4 + H // 10], fill=255)
    mask = mask.resize((W, H)).filter(ImageFilter.GaussianBlur(90))
    dark = Image.new("RGB", (W, H), (2, 2, 10))
    return Image.composite(img, Image.blend(img, dark, strength), mask)


def chrome_poly(img, pts, top=(225, 240, 255), mid=(120, 160, 205),
                bot=(38, 52, 96)):
    """Polygon filled with a chrome gradient + bright rim."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = int(min(xs)), int(max(xs)), int(min(ys)), int(max(ys))
    grad = vgrad(max(x1 - x0, 1), max(y1 - y0, 1),
                 [(0, top), (0.42, mid), (0.55, (245, 250, 255)), (1, bot)])
    mask = Image.new("L", grad.size, 0)
    ImageDraw.Draw(mask).polygon([(x - x0, y - y0) for x, y in pts], fill=255)
    img.paste(grad, (x0, y0), mask)
    ImageDraw.Draw(img).line(pts + [pts[0]], fill=(240, 248, 255), width=3)
    return img


def ring_planet(img, cx, cy, r, hue_a=MAGENTA, hue_b=CYAN):
    """Chrome banded planet with a glowing tilted ring."""
    img = glow(img, cx, cy, r * 1.7, hue_a, 0.35)
    d = ImageDraw.Draw(img, "RGBA")
    # back half of ring
    for k in range(5):
        rr = r * (1.45 + k * 0.16)
        col = lerp(hue_b, hue_a, k / 4)
        d.arc([cx - rr, cy - rr * 0.30, cx + rr, cy + rr * 0.30],
              180, 360, fill=col + (210,), width=7)
    # planet disc with horizontal airbrush bands
    disc = Image.new("RGBA", (int(r * 2), int(r * 2)), (0, 0, 0, 0))
    dd = ImageDraw.Draw(disc)
    bands = [(0, (255, 190, 235)), (0.3, hue_a), (0.52, (90, 40, 170)),
             (0.72, hue_b), (1, (20, 30, 90))]
    band_img = vgrad(int(r * 2), int(r * 2), bands).convert("RGBA")
    dd.ellipse([0, 0, r * 2, r * 2], fill=(255, 255, 255, 255))
    disc = Image.composite(band_img, disc, disc.split()[3])
    # terminator shadow
    sh = Image.new("RGBA", disc.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([r * 0.55, -r * 0.2, r * 2.3, r * 2.2],
                               fill=(4, 4, 26, 165))
    sh = sh.filter(ImageFilter.GaussianBlur(r * 0.16))
    sh.putalpha(ImageChops.multiply(sh.split()[3], disc.split()[3]))
    disc = Image.alpha_composite(disc, sh)
    img.paste(disc, (int(cx - r), int(cy - r)), disc)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 235, 250, 200), width=3)
    for k in range(5):  # front half of ring
        rr = r * (1.45 + k * 0.16)
        col = lerp(hue_b, hue_a, k / 4)
        d.arc([cx - rr, cy - rr * 0.30, cx + rr, cy + rr * 0.30],
              0, 180, fill=col + (235,), width=7)
    return img


def crystal(img, cx, cy, w, h, colour=CYAN, lean=0.0):
    """Faceted translucent crystal with inner glow."""
    tip = (cx + lean * w, cy - h)
    pts = [(cx - w / 2, cy), (cx - w * 0.30, cy - h * 0.62), tip,
           (cx + w * 0.34, cy - h * 0.58), (cx + w / 2, cy)]
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon(pts, fill=colour + (168,))
    d.polygon([pts[0], pts[1], tip, (cx, cy)], fill=(255, 255, 255, 70))
    d.polygon([tip, pts[3], pts[4], (cx, cy)], fill=(10, 20, 70, 80))
    d.line([tip, (cx, cy)], fill=(255, 255, 255, 190), width=3)
    d.line(pts + [pts[0]], fill=(230, 250, 255, 220), width=3)
    img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
    return glow(img, cx, cy - h * 0.45, w * 0.85, colour, 0.30)


def sigil(img, cx, cy, r, t, colour=GOLD, width=4):
    """Rotating glowing magic circle: rings, ticks, inner star polygon."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rot = t * 0.25
    for rr, wd in [(r, width), (r * 0.86, 2), (r * 0.58, 2)]:
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                  outline=colour + (225,), width=wd)
    for i in range(24):  # rune ticks
        a = rot + i * math.tau / 24
        r1 = r * (0.90 if i % 2 else 0.84)
        d.line([(cx + r1 * math.cos(a), cy + r1 * math.sin(a)),
                (cx + r * 0.98 * math.cos(a), cy + r * 0.98 * math.sin(a))],
               fill=colour + (230,), width=3)
    for k in range(2):  # eight-point star: two squares, original geometry
        pts = []
        for i in range(4):
            a = -rot * 0.7 + k * math.pi / 4 + i * math.pi / 2 - math.pi / 2
            pts.append((cx + r * 0.58 * math.cos(a), cy + r * 0.58 * math.sin(a)))
        d.line(pts + [pts[0]], fill=colour + (200,), width=3)
    for i in range(8):
        a = rot * 1.4 + i * math.tau / 8
        x, y = cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a)
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=PALE + (240,))
    blurred = layer.filter(ImageFilter.GaussianBlur(6))
    img = ImageChops.screen(img, blurred.convert("RGB"))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def crescent(d, cx, cy, r, colour=GOLD, glow_r=0):
    """Gold crescent moon motif - the traveller's remembered clasp."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour)
    d.ellipse([cx - r * 0.25, cy - r * 0.92, cx + r * 1.35, cy + r * 0.92],
              fill=(0, 0, 0, 0))


def draw_traveller(img, cx, base_y, height, t=0.0, pose="stand",
                   staff_side=1, sway=0.0):
    """The lead: indigo hood, glowing eyes, teal cloak, crescent clasp,
    staff with cyan orb. Drawn at 2x on an overlay for clean edges."""
    S = 2
    ov = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    h = height * S
    cx, base_y = cx * S, base_y * S
    bob = math.sin(t * 2.2) * h * 0.008 if pose == "walk" else math.sin(t * 1.4) * h * 0.005
    top = base_y - h + bob
    head_r = h * 0.115
    head_cy = top + head_r * 1.25
    shoulder_y = head_cy + head_r * 1.15
    hem_y = base_y + bob * 0.4
    spread = h * (0.30 if pose in ("spell", "raise") else 0.24)
    sway_px = sway * h * 0.05 + math.sin(t * 1.8) * h * 0.012

    # cloak: flowing bell shape, teal with darker folds
    cloak = [(cx - head_r * 0.9, shoulder_y),
             (cx - spread, hem_y - h * 0.02),
             (cx - spread * 0.45 + sway_px, hem_y),
             (cx + sway_px, hem_y - h * 0.015),
             (cx + spread * 0.5 + sway_px, hem_y),
             (cx + spread, hem_y - h * 0.02),
             (cx + head_r * 0.9, shoulder_y)]
    d.polygon(cloak, fill=(8, 96, 110, 255))
    for f in (-0.55, -0.2, 0.18, 0.55):  # fold shading
        d.line([(cx + f * head_r, shoulder_y + h * 0.03),
                (cx + f * spread + sway_px, hem_y - h * 0.01)],
               fill=(4, 52, 66, 160), width=int(h * 0.016))
    d.line(cloak[1:6], fill=GOLD + (255,), width=int(h * 0.012))  # gold hem
    # chest panel
    d.polygon([(cx - head_r * 0.72, shoulder_y), (cx + head_r * 0.72, shoulder_y),
               (cx + head_r * 0.42, shoulder_y + h * 0.30),
               (cx - head_r * 0.42, shoulder_y + h * 0.30)],
              fill=(16, 60, 96, 255))
    d.line([(cx - head_r * 0.72, shoulder_y), (cx - head_r * 0.42, shoulder_y + h * 0.30)],
           fill=GOLD + (255,), width=int(h * 0.010))
    d.line([(cx + head_r * 0.72, shoulder_y), (cx + head_r * 0.42, shoulder_y + h * 0.30)],
           fill=GOLD + (255,), width=int(h * 0.010))

    # staff (behind hand, orb above head height)
    sx = cx + staff_side * h * 0.30
    orb_y = top + h * (0.02 if pose == "raise" else 0.10)
    d.line([sx, hem_y - h * 0.02, sx, orb_y], fill=(92, 60, 34, 255),
           width=int(h * 0.020))
    d.line([sx, hem_y - h * 0.02, sx, orb_y], fill=(150, 104, 58, 255),
           width=int(h * 0.008))
    orb_r = h * 0.055 * (1 + 0.10 * math.sin(t * 3.0))
    for rr, a in [(orb_r * 2.6, 46), (orb_r * 1.8, 80), (orb_r * 1.25, 130)]:
        d.ellipse([sx - rr, orb_y - rr, sx + rr, orb_y + rr],
                  fill=CYAN + (a,))
    d.ellipse([sx - orb_r, orb_y - orb_r, sx + orb_r, orb_y + orb_r],
              fill=(205, 252, 255, 255))
    d.ellipse([sx - orb_r * 0.45, orb_y - orb_r * 0.55,
               sx + orb_r * 0.1, orb_y - orb_r * 0.05], fill=(255, 255, 255, 255))
    # crescent cradle holding the orb
    d.arc([sx - orb_r * 1.5, orb_y - orb_r * 1.5, sx + orb_r * 1.5, orb_y + orb_r * 1.5],
          25, 155, fill=GOLD + (255,), width=int(h * 0.014))

    # arm to staff
    hand_y = shoulder_y + h * (0.10 if pose == "raise" else 0.20)
    d.line([(cx + staff_side * head_r * 0.8, shoulder_y + h * 0.04),
            (sx, hand_y)], fill=(8, 96, 110, 255), width=int(h * 0.055))
    d.ellipse([sx - h * 0.028, hand_y - h * 0.028, sx + h * 0.028, hand_y + h * 0.028],
              fill=(232, 190, 150, 255))
    if pose in ("spell", "raise"):  # free arm lifted, sleeve flaring
        hx, hy = cx - staff_side * h * 0.30, shoulder_y - h * 0.06
        d.polygon([(cx - staff_side * head_r * 0.8, shoulder_y),
                   (hx, hy), (hx - staff_side * h * 0.05, hy + h * 0.16),
                   (cx - staff_side * head_r * 0.5, shoulder_y + h * 0.16)],
                  fill=(8, 96, 110, 255))
        d.ellipse([hx - h * 0.026, hy - h * 0.026, hx + h * 0.026, hy + h * 0.026],
                  fill=(232, 190, 150, 255))

    # hood: deep indigo, pointed peak, gold trim
    hood = [(cx, top - head_r * 0.62),
            (cx + head_r * 0.85, top + head_r * 0.18),
            (cx + head_r * 1.30, head_cy - head_r * 0.30),
            (cx + head_r * 1.18, head_cy + head_r * 0.75),
            (cx + head_r * 0.95, shoulder_y + h * 0.05),
            (cx - head_r * 0.95, shoulder_y + h * 0.05),
            (cx - head_r * 1.18, head_cy + head_r * 0.75),
            (cx - head_r * 1.30, head_cy - head_r * 0.30),
            (cx - head_r * 0.85, top + head_r * 0.18)]
    d.polygon(hood, fill=(30, 22, 96, 255))
    d.polygon([(cx, top - head_r * 0.55), (cx + head_r * 1.28, head_cy - head_r * 0.35),
               (cx + head_r * 0.4, head_cy - head_r * 0.5)],
              fill=(58, 44, 150, 255))  # lit side
    # face in soft shadow
    d.ellipse([cx - head_r * 0.78, head_cy - head_r * 0.95,
               cx + head_r * 0.78, head_cy + head_r * 1.02],
              fill=(26, 18, 44, 255))
    d.ellipse([cx - head_r * 0.55, head_cy - head_r * 0.55,
               cx + head_r * 0.55, head_cy + head_r * 0.95],
              fill=(52, 36, 66, 255))
    # hood rim + gold trim arc
    d.arc([cx - head_r * 1.02, head_cy - head_r * 1.28,
           cx + head_r * 1.02, head_cy + head_r * 1.28],
          195, 345, fill=GOLD + (255,), width=int(h * 0.014))
    # glowing warm eyes
    for sgn in (-1, 1):
        ex = cx + sgn * head_r * 0.34
        ey = head_cy - head_r * 0.08
        for rr, a in [(head_r * 0.24, 52), (head_r * 0.13, 110)]:
            d.ellipse([ex - rr, ey - rr * 0.62, ex + rr, ey + rr * 0.62],
                      fill=(255, 176, 66, a))
        d.ellipse([ex - head_r * 0.075, ey - head_r * 0.055,
                   ex + head_r * 0.075, ey + head_r * 0.055],
                  fill=(255, 226, 150, 255))

    # gold crescent clasp at chest - the remembered motif
    clasp_y = shoulder_y + h * 0.115
    cr = h * 0.040
    for rr, a in [(cr * 2.0, 26), (cr * 1.4, 52)]:
        d.ellipse([cx - rr, clasp_y - rr, cx + rr, clasp_y + rr],
                  fill=GOLD + (a,))
    d.ellipse([cx - cr, clasp_y - cr, cx + cr, clasp_y + cr], fill=GOLD + (255,))
    d.ellipse([cx - cr * 0.18, clasp_y - cr * 0.94,
               cx + cr * 1.42, clasp_y + cr * 0.94], fill=(16, 60, 96, 255))
    sx2, sy2 = cx + cr * 0.95, clasp_y - cr * 0.75  # tiny star beside crescent
    d.line([sx2 - cr * 0.4, sy2, sx2 + cr * 0.4, sy2], fill=PALE + (255,), width=int(h * 0.008))
    d.line([sx2, sy2 - cr * 0.4, sx2, sy2 + cr * 0.4], fill=PALE + (255,), width=int(h * 0.008))

    ov = ov.resize((W, H), Image.LANCZOS)
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def draw_fox(img, cx, base_y, size, t=0.0, flip=1):
    """Crystal fox made of starlight - the companion."""
    S = 2
    ov = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    s = size * S
    cx, base_y = cx * S, base_y * S
    pulse = 0.85 + 0.15 * math.sin(t * 2.6)
    body = (105, 218, 255, int(225 * pulse))
    deep = (38, 128, 238, int(228 * pulse))
    f = flip
    # tail: big glowing plume sweeping up behind
    tail = [(cx - f * s * 0.40, base_y - s * 0.48),
            (cx - f * s * 1.02, base_y - s * 1.02),
            (cx - f * s * 1.10, base_y - s * 0.55),
            (cx - f * s * 0.78, base_y - s * 0.16),
            (cx - f * s * 0.48, base_y - s * 0.20)]
    d.polygon(tail, fill=deep)
    d.polygon([(cx - f * s * 1.02, base_y - s * 1.02),
               (cx - f * s * 0.82, base_y - s * 0.74),
               (cx - f * s * 1.10, base_y - s * 0.55)], fill=(255, 255, 255, 210))
    # slim body, chest up toward the head
    d.polygon([(cx - f * s * 0.50, base_y - s * 0.52),
               (cx - f * s * 0.10, base_y - s * 0.62),
               (cx + f * s * 0.34, base_y - s * 0.66),
               (cx + f * s * 0.50, base_y - s * 0.38),
               (cx + f * s * 0.28, base_y - s * 0.26),
               (cx - f * s * 0.28, base_y - s * 0.24)], fill=body)
    for lx, bend in [(-0.38, -0.04), (-0.20, 0.03), (0.26, 0.04), (0.42, -0.03)]:
        d.line([(cx + f * s * lx, base_y - s * 0.30),
                (cx + f * s * (lx + bend), base_y - s * 0.14),
                (cx + f * s * lx, base_y)],
               fill=body, width=int(s * 0.065))
    # head with tall crystal ears, nose toward +f
    hx, hy = cx + f * s * 0.54, base_y - s * 0.80
    for sgn in (-1, 1):
        d.polygon([(hx - f * s * 0.06 + sgn * s * 0.07, hy - s * 0.12),
                   (hx - f * s * 0.02 + sgn * s * 0.13, hy - s * 0.46),
                   (hx + f * s * 0.10 + sgn * s * 0.06, hy - s * 0.10)], fill=deep)
    d.polygon([(hx - f * s * 0.20, hy - s * 0.16), (hx + f * s * 0.42, hy + s * 0.06),
               (hx + f * s * 0.10, hy + s * 0.24), (hx - f * s * 0.24, hy + s * 0.16)],
              fill=body)
    nose = sorted([hx + f * s * 0.36, hx + f * s * 0.46])
    d.ellipse([nose[0], hy + s * 0.01, nose[1], hy + s * 0.11],
              fill=(255, 255, 255, 255))  # glowing nose
    eye = sorted([hx + f * s * 0.10, hx + f * s * 0.20])
    d.ellipse([eye[0], hy - s * 0.06, eye[1], hy + s * 0.04],
              fill=(20, 30, 90, 255))     # eye
    # star sparkles on the coat
    rng = random.Random(7)
    for _ in range(14):
        x = cx + rng.uniform(-0.45, 0.45) * s
        y = base_y - rng.uniform(0.25, 0.62) * s
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255, 230))
    ov = ov.resize((W, H), Image.LANCZOS)
    img = glow(img, cx / S, base_y / S - size * 0.45, size * 1.15, CYAN, 0.28)
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def aurora(img, t, colours=(CYAN, (90, 255, 190), MAGENTA)):
    layer = Image.new("RGB", img.size, (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for k, col in enumerate(colours):
        pts_top, pts_bot = [], []
        for x in range(-40, W + 41, 20):
            y = 150 + k * 85 + 60 * math.sin(x / 190 + t * 0.5 + k * 1.4)
            pts_top.append((x, y))
            pts_bot.append((x, y + 95 + 30 * math.sin(x / 150 + t * 0.4)))
        c = tuple(int(v * 0.36) for v in col)
        d.polygon(pts_top + pts_bot[::-1], fill=c)
    layer = layer.filter(ImageFilter.GaussianBlur(34))
    return ImageChops.screen(img, layer)


# ---------------------------------------------------------------- backgrounds
def bg_base(seed, top, mid, bot, neb_colours):
    img = vgrad(W, H, [(0, top), (0.55, mid), (1, bot)])
    img = nebula(img, seed, neb_colours)
    img = starfield(img, seed + 100, 320)
    return img


BACKGROUNDS = {}


def background(shot):
    if shot in BACKGROUNDS:
        return BACKGROUNDS[shot].copy()
    if shot == 0:
        img = bg_base(11, (16, 8, 58), (52, 16, 96), (10, 8, 44),
                      [MAGENTA, VIOLET, CYAN])
        img = ring_planet(img, 360, 330, 215)
    elif shot == 1:
        img = bg_base(22, (10, 14, 66), (30, 30, 110), (6, 20, 60),
                      [CYAN, VIOLET, (40, 90, 220)])
        img = ring_planet(img, 128, 215, 72, CYAN, MAGENTA)   # twin moons
        img = ring_planet(img, 600, 150, 50, GOLD, CYAN)
    elif shot == 2:
        img = bg_base(33, (20, 8, 64), (70, 20, 110), (12, 10, 50),
                      [MAGENTA, (255, 120, 200), VIOLET])
    elif shot == 3:
        img = bg_base(44, (8, 6, 44), (36, 14, 92), (8, 6, 40),
                      [VIOLET, CYAN, MAGENTA])
    elif shot == 4:
        img = bg_base(55, (12, 20, 72), (24, 60, 110), (8, 24, 58),
                      [CYAN, (70, 200, 255), VIOLET])
    elif shot == 5:
        img = bg_base(66, (14, 10, 70), (54, 24, 116), (10, 16, 62),
                      [MAGENTA, CYAN, VIOLET])
    elif shot == 6:
        img = bg_base(77, (6, 4, 36), (30, 10, 70), (6, 6, 34),
                      [VIOLET, MAGENTA])
    else:
        img = bg_base(88, (58, 26, 84), (150, 60, 96), (40, 20, 70),
                      [GOLD, MAGENTA, (255, 150, 90)])
        img = ring_planet(img, 360, 300, 190, GOLD, MAGENTA)
    BACKGROUNDS[shot] = img
    return img.copy()


def pan_zoom(img, t, zoom=0.05, dx=0.0, dy=0.0):
    """Slow push-in: crop a shrinking window, resize back."""
    z = 1.0 + zoom * t
    cw, ch = int(W / z), int(H / z)
    x0 = int((W - cw) / 2 + dx * t)
    y0 = int((H - ch) / 2 + dy * t)
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)


# ------------------------------------------------------------------- shots
def shot_frame(shot, lt, gt):
    """lt: 0..1 inside the shot, gt: global seconds."""
    img = pan_zoom(background(shot), lt, zoom=0.045,
                   dx=(-14 if shot % 2 else 14), dy=-10)

    if shot == 0:  # opening grab: huge traveller, sigil halo, ring planet
        img = sigil(img, 360, 470, 305, gt, GOLD, 5)
        img = glow(img, 360, 470, 330, MAGENTA, 0.22)
        img = draw_traveller(img, 360, 1215, 880, gt, "stand", staff_side=1)
        img = crystal(img, 78, 1245, 105, 300, CYAN, lean=0.25)
        img = crystal(img, 648, 1255, 90, 240, MAGENTA, lean=-0.3)

    elif shot == 1:  # chrome causeway over a star sea to a crystal gate
        d = ImageDraw.Draw(img, "RGBA")
        # star sea
        rng = random.Random(5)
        for _ in range(220):
            x, y = rng.uniform(0, W), rng.uniform(820, H)
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=PALE + (rng.randint(90, 220),))
        # crystal gate
        img = glow(img, 360, 560, 250, CYAN, 0.4)
        img = crystal(img, 262, 800, 120, 470, CYAN, lean=0.18)
        img = crystal(img, 458, 800, 120, 470, MAGENTA, lean=-0.18)
        img = crystal(img, 360, 760, 80, 300, VIOLET)
        d = ImageDraw.Draw(img, "RGBA")
        d.arc([238, 300, 482, 620], 180, 360, fill=GOLD + (255,), width=9)
        # causeway in perspective
        img = chrome_poly(img, [(318, 800), (402, 800), (620, 1280), (100, 1280)])
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(7):
            f = i / 6
            y = 820 + f * 440
            half = 44 + f * 215
            d.line([360 - half, y, 360 + half, y], fill=CYAN + (200,), width=4)
        d.line([318, 800, 100, 1280], fill=GOLD + (255,), width=6)
        d.line([402, 800, 620, 1280], fill=GOLD + (255,), width=6)
        walk_x = 330 + 30 * lt
        img = draw_traveller(img, walk_x, 1150, 430, gt, "walk", staff_side=1)

    elif shot == 2:  # chrome geometry + giant crystals, beam of magic
        bob = math.sin(gt * 1.3) * 14
        # floating chrome pyramid
        img = chrome_poly(img, [(360, 210 + bob), (520, 470 + bob), (200, 470 + bob)],
                          top=(255, 215, 245), mid=(150, 90, 205), bot=(52, 30, 110))
        img = chrome_poly(img, [(360, 210 + bob), (520, 470 + bob), (360, 470 + bob)],
                          top=(190, 240, 255), mid=(80, 130, 215), bot=(26, 38, 96))
        d = ImageDraw.Draw(img, "RGBA")
        for k in range(3):  # torus rings around pyramid
            rr = 265 + k * 42
            col = [CYAN, GOLD, MAGENTA][k]
            d.arc([360 - rr, 400 + bob - rr * 0.30, 360 + rr, 400 + bob + rr * 0.30],
                  0, 360, fill=col + (220,), width=6)
        img = crystal(img, 105, 1220, 150, 520, CYAN, lean=0.22)
        img = crystal(img, 620, 1240, 170, 620, MAGENTA, lean=-0.2)
        img = crystal(img, 520, 1250, 95, 330, GOLD, lean=-0.3)
        img = crystal(img, 205, 1260, 85, 280, VIOLET, lean=0.3)
        # traveller raises staff, beam to the pyramid
        img = draw_traveller(img, 330, 1235, 560, gt, "raise", staff_side=1)
        orb = (330 + 560 * 0.30, 1235 - 560 + 560 * 0.02)
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        for wd, a in [(26, 60), (13, 120), (5, 255)]:
            ld.line([orb, (360, 470 + bob)], fill=CYAN + (a,), width=wd)
        img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
        img = glow(img, 360, 470 + bob, 130, CYAN, 0.5)

    elif shot == 3:  # spell inside a huge sigil, stars spiralling up
        img = sigil(img, 360, 560, 330, gt, CYAN, 5)
        img = sigil(img, 360, 560, 215, -gt * 0.8, GOLD, 3)
        img = glow(img, 360, 560, 350, VIOLET, 0.30)
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(90):  # spiral of rising stars
            f = (i / 90 + gt * 0.06) % 1.0
            a = f * math.tau * 2.2 + i
            r = 60 + f * 290
            x, y = 360 + r * math.cos(a), 1080 - f * 950
            s = 2 + f * 4
            d.ellipse([x - s, y - s, x + s, y + s],
                      fill=(255, 226, 150, int(255 * (1 - f * 0.6))))
        # ground sigil ellipse
        d.ellipse([90, 1060, 630, 1210], outline=GOLD + (255,), width=6)
        d.ellipse([140, 1085, 580, 1185], outline=CYAN + (230,), width=4)
        img = draw_traveller(img, 360, 1175, 700, gt, "spell", staff_side=1, sway=0.6)

    elif shot == 4:  # crystal fox companion meets the traveller
        img = aurora(img, gt)
        img = crystal(img, 92, 1180, 120, 420, CYAN, lean=0.25)
        img = crystal(img, 640, 1190, 105, 350, VIOLET, lean=-0.25)
        # moonlit ground
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([-160, 1040, 880, 1420], fill=(16, 34, 84, 255))
        d.arc([-160, 1040, 880, 1420], 180, 360, fill=CYAN + (255,), width=5)
        img = draw_traveller(img, 258, 1145, 640, gt, "stand", staff_side=1)
        orb = (258 + 640 * 0.30, 1145 - 640 + 640 * 0.10)
        img = draw_fox(img, 520, 1155, 250, gt, flip=-1)
        img = glow(img, orb[0], orb[1], 120, GOLD, 0.45)  # nose meets orb light
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(16):  # firefly stars between them
            x = orb[0] + 40 * math.sin(gt * 2 + i * 2.4)
            y = orb[1] + 55 + i * 9 + 14 * math.cos(gt * 1.7 + i)
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 230, 160, 230))

    elif shot == 5:  # crescent star-sail boat across nebula waves
        img = aurora(img, gt)
        d = ImageDraw.Draw(img, "RGBA")
        for k in range(4):  # nebula waves
            col = [MAGENTA, VIOLET, CYAN, TEAL][k]
            pts = []
            for x in range(-20, W + 21, 16):
                y = 900 + k * 95 + 42 * math.sin(x / 130 + gt * 0.9 + k * 1.7)
                pts.append((x, y))
            d.line(pts, fill=col + (235,), width=10)
            d.line([(x, y + 16) for x, y in pts], fill=PALE + (110,), width=3)
        bob = math.sin(gt * 1.6) * 12
        # crescent hull
        hull = Image.new("RGBA", img.size, (0, 0, 0, 0))
        hd = ImageDraw.Draw(hull)
        hd.pieslice([95, 600 + bob, 625, 1030 + bob], 12, 168, fill=(120, 74, 20, 255))
        hd.pieslice([150, 565 + bob, 570, 945 + bob], 12, 168, fill=(0, 0, 0, 0))
        hd.arc([95, 600 + bob, 625, 1030 + bob], 12, 168, fill=GOLD + (255,), width=10)
        img = Image.alpha_composite(img.convert("RGBA"), hull).convert("RGB")
        # mast + star sail
        d = ImageDraw.Draw(img, "RGBA")
        d.line([360, 800 + bob, 360, 300 + bob], fill=(92, 60, 34, 255), width=11)
        sail = [(368, 315 + bob), (368, 720 + bob),
                (585 + 18 * math.sin(gt * 2.0), 640 + bob)]
        d.polygon(sail, fill=(245, 240, 255, 235))
        d.polygon([(368, 315 + bob), (368, 520 + bob),
                   (520, 480 + bob)], fill=(255, 190, 230, 200))
        d.line(sail + [sail[0]], fill=GOLD + (255,), width=5)
        # crescent emblem on sail
        d.ellipse([405, 470 + bob, 475, 540 + bob], fill=MAGENTA + (255,))
        d.ellipse([428, 462 + bob, 498, 532 + bob], fill=(245, 240, 255, 255))
        img = draw_traveller(img, 300, 845 + bob, 470, gt, "stand", staff_side=-1)
        img = draw_fox(img, 455, 855 + bob, 130, gt, flip=1)

    elif shot == 6:  # eclipse portal, traveller steps toward the light
        img = glow(img, 360, 470, 380, GOLD, 0.5)
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(36):  # light rays
            a = i * math.tau / 36 + gt * 0.05
            r1, r2 = 215, 330 + 60 * math.sin(gt * 2 + i)
            d.line([(360 + r1 * math.cos(a), 470 + r1 * math.sin(a)),
                    (360 + r2 * math.cos(a), 470 + r2 * math.sin(a))],
                   fill=(255, 220, 150, 170), width=5)
        d.ellipse([150, 260, 570, 680], fill=(5, 4, 22, 255))       # eclipse disc
        d.ellipse([150, 260, 570, 680], outline=(255, 226, 160, 255), width=10)
        d.ellipse([132, 242, 588, 698], outline=MAGENTA + (200,), width=5)
        img = sigil(img, 360, 470, 268, gt, GOLD, 4)
        # causeway of light + silhouette traveller (backlit: darker cloak)
        d = ImageDraw.Draw(img, "RGBA")
        d.polygon([(322, 700), (398, 700), (560, 1280), (160, 1280)],
                  fill=(255, 214, 140, 90))
        img = crystal(img, 95, 1240, 110, 380, VIOLET, lean=0.25)
        img = crystal(img, 630, 1250, 110, 420, CYAN, lean=-0.25)
        img = draw_traveller(img, 360, 1190, 590, gt, "walk", staff_side=1)

    else:  # shot 7: dawn return, echo of shot 1, fox beside, title
        img = sigil(img, 360, 455, 300, gt, GOLD, 5)
        img = glow(img, 360, 455, 340, GOLD, 0.30)
        img = draw_traveller(img, 315, 1135, 820, gt, "stand", staff_side=1)
        img = draw_fox(img, 518, 1148, 188, gt, flip=-1)
        img = crystal(img, 70, 1180, 95, 270, GOLD, lean=0.25)
        # the one piece of text in the video
        d = ImageDraw.Draw(img, "RGBA")
        try:
            font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 74)
        except OSError:
            font = ImageFont.load_default()
        text = "ASTRAL AGE"
        tw = d.textlength(text, font=font)
        fade = min(1.0, lt * 2.2)
        for dx, dy in [(3, 3), (-3, 3), (3, -3), (-3, -3)]:
            d.text(((W - tw) / 2 + dx, 1172 + dy), text, font=font,
                   fill=(30, 10, 60, int(230 * fade)))
        d.text(((W - tw) / 2, 1172), text, font=font,
               fill=(255, 232, 170, int(255 * fade)))

    img = starfield(img, 900 + shot, 90, twinkle=1.0, t=gt)
    return vignette(img)


def render_frames():
    os.makedirs(FRAMES, exist_ok=True)
    total = int(DUR * FPS)
    fade = 0.35  # seconds of crossfade at each cut; samples sit mid-shot
    for n in range(total):
        gt = n / FPS
        shot = min(int(gt // SHOT_S), SHOTS - 1)
        lt = (gt - shot * SHOT_S) / SHOT_S
        img = shot_frame(shot, lt, gt)
        into = gt - shot * SHOT_S
        if shot > 0 and into < fade:
            prev = shot_frame(shot - 1, 1.0, gt - into)
            img = Image.blend(prev, img, into / fade)
        img.save(os.path.join(FRAMES, f"f{n:04d}.png"))
        if n % 72 == 0:
            print(f"frame {n}/{total}", flush=True)
    print("frames done", total)


# -------------------------------------------------------------------- audio
def synth_audio(path):
    """Original score: slow Am-F-C-G pad, soft arpeggio bells, swell."""
    sr = 44100
    n = int(DUR * sr)
    t = np.arange(n) / sr
    out = np.zeros((n, 2), dtype=np.float64)
    chords = [  # Am, F, C, G, Am, F, C, Am  (root, third, fifth, ninth Hz-ish)
        [110.00, 164.81, 261.63, 329.63],
        [87.31, 130.81, 220.00, 261.63],
        [98.00, 146.83, 246.94, 293.66],
        [98.00, 146.83, 196.00, 293.66],
        [110.00, 164.81, 261.63, 329.63],
        [87.31, 130.81, 220.00, 261.63],
        [130.81, 196.00, 261.63, 392.00],
        [110.00, 164.81, 261.63, 440.00],
    ]
    for ci, chord in enumerate(chords):
        start = ci * SHOT_S
        seg = (t >= start) & (t < start + SHOT_S + 1.5)
        tt = t[seg] - start
        env = np.minimum(tt / 1.6, 1.0) * np.exp(-np.maximum(tt - SHOT_S, 0) / 0.9)
        swell = 0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * tt + ci)
        for fi, f in enumerate(chord):
            for harm, amp in [(1, 0.16), (2, 0.05), (3, 0.018)]:
                wave_ = np.sin(2 * np.pi * f * harm * tt + fi * 0.7)
                detune = np.sin(2 * np.pi * f * harm * 1.003 * tt + fi)
                out[seg, 0] += amp * env * swell * (wave_ * 0.7 + detune * 0.3)
                out[seg, 1] += amp * env * swell * (wave_ * 0.3 + detune * 0.7)
    # arpeggio bells, A minor pentatonic, gentle stereo ping-pong
    scale = [440.0, 523.25, 587.33, 659.25, 783.99, 880.0]
    rng = random.Random(42)
    step = 0.75
    for i in range(int(DUR / step)):
        f = scale[rng.randrange(len(scale))] * (2 if rng.random() < 0.18 else 1)
        start = i * step + 0.2
        seg = (t >= start) & (t < start + 2.2)
        tt = t[seg] - start
        bell = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.76 * tt)
                ) * np.exp(-tt * 2.1) * 0.11
        side = i % 2
        out[seg, side] += bell
        out[seg, 1 - side] += bell * 0.45
    # master fade in/out + soft limit
    fade = np.minimum(t / 1.2, 1.0) * np.minimum((DUR - t) / 2.0, 1.0)
    out *= fade[:, None]
    out = np.tanh(out * 1.15) * 0.82
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print("audio done", path)


def main():
    render_frames()
    wav = os.path.join(ROOT, "score.wav")
    synth_audio(wav)
    out = os.path.join(ROOT, "video.mp4")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-framerate", str(FPS), "-i", os.path.join(FRAMES, "f%04d.png"),
         "-i", wav,
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21",
         "-preset", "medium", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "128k", "-shortest",
         "-movflags", "+faststart", out],
        check=True)
    print("video done", out)


if __name__ == "__main__":
    main()
