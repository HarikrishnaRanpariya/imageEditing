"""Generate the ornamental SVG assets used by the templates (deterministic, no external art).

Run:  scripts/bapsla ornaments      (or  python -m bapsla ornaments)
Outputs into assets/ornaments/: lotus-mandala, divider, jali, corner (masks tinted with the palette accent via
`currentColor`), toran, diya, morpankh, flower (full colour), soundwaves (mask) and a singhasan sample.
Singhasan frames are generated per bay size at render time (`singhasan(w, h, uid)`).
"""
from __future__ import annotations

import math
import re

from bapsla.config import ASSETS


def _petal(cx: float, cy: float, r_in: float, r_out: float, angle: float, width: float) -> str:
    """A pointed lotus petal from radius r_in to r_out centred on `angle` (degrees)."""
    a = math.radians(angle)
    w = math.radians(width)
    p0 = (cx + r_in * math.cos(a), cy + r_in * math.sin(a))
    tip = (cx + r_out * math.cos(a), cy + r_out * math.sin(a))
    mid_r = r_in + (r_out - r_in) * 0.55
    c1 = (cx + mid_r * math.cos(a - w), cy + mid_r * math.sin(a - w))
    c2 = (cx + mid_r * math.cos(a + w), cy + mid_r * math.sin(a + w))
    f = lambda p: f"{p[0]:.2f},{p[1]:.2f}"  # noqa: E731
    return f'<path d="M{f(p0)} Q{f(c1)} {f(tip)} Q{f(c2)} {f(p0)} Z"/>'


def lotus_mandala() -> str:
    cx = cy = 500
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" fill="none" '
             'stroke="currentColor" stroke-linejoin="round">']
    rings = [  # (count, r_in, r_out, half-width deg, stroke, rotation offset)
        (8, 40, 150, 18, 4, 0), (16, 120, 260, 10, 3, 11.25), (24, 230, 360, 7, 2.5, 0),
        (32, 340, 450, 5, 2, 5.625), (48, 440, 495, 3.2, 1.6, 0)]
    for count, r_in, r_out, hw, sw, rot in rings:
        parts.append(f'<g stroke-width="{sw}">')
        for i in range(count):
            parts.append(_petal(cx, cy, r_in, r_out, rot + i * 360 / count, hw))
        parts.append("</g>")
    for r, sw in ((36, 4), (118, 2), (228, 2), (338, 1.6), (438, 1.6), (497, 2)):
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" stroke-width="{sw}"/>')
    for i in range(64):
        a = math.radians(i * 360 / 64)
        parts.append(f'<circle cx="{cx + 470 * math.cos(a):.1f}" cy="{cy + 470 * math.sin(a):.1f}" r="4" '
                     'fill="currentColor" stroke="none"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="16" fill="currentColor" stroke="none"/>')
    parts.append("</svg>")
    return "\n".join(parts)


def divider() -> str:
    """Horizontal divider: tapering lines, diamonds and a central lotus bud."""
    w, h, cx, cy = 1200, 120, 600, 60
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" fill="currentColor">']
    p.append(f'<path d="M40,{cy} L{cx - 110},{cy - 3} L{cx - 110},{cy + 3} Z"/>')
    p.append(f'<path d="M{w - 40},{cy} L{cx + 110},{cy - 3} L{cx + 110},{cy + 3} Z"/>')
    for x in (cx - 140, cx + 140):
        p.append(f'<path d="M{x},{cy - 14} L{x + 14},{cy} L{x},{cy + 14} L{x - 14},{cy} Z"/>')
    for x in (cx - 180, cx + 180, cx - 215, cx + 215):
        p.append(f'<circle cx="{x}" cy="{cy}" r="5"/>')
    p.append('<g fill="none" stroke="currentColor" stroke-width="4">')
    for ang, rin, rout in ((0, 6, 52), (-38, 8, 44), (38, 8, 44), (-75, 8, 34), (75, 8, 34)):
        p.append(_petal(cx, cy + 22, rin, rout, -90 + ang, 16))
    p.append("</g>")
    p.append(f'<path d="M{cx - 80},{cy + 24} Q{cx},{cy + 44} {cx + 80},{cy + 24}" fill="none" '
             'stroke="currentColor" stroke-width="4"/>')
    p.append("</svg>")
    return "\n".join(p)


def jali() -> str:
    """Seamless lattice tile (overlapping circles - 'flower of life' jali)."""
    s, r = 120, 60
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s} {s}" width="{s}" height="{s}" '
         'fill="none" stroke="currentColor" stroke-width="1.6">']
    for x in (0, s / 2, s):
        for y in (0, s / 2, s):
            p.append(f'<circle cx="{x}" cy="{y}" r="{r}"/>')
    p.append(f'<circle cx="{s/2}" cy="{s/2}" r="6" fill="currentColor" stroke="none"/>')
    p.append("</svg>")
    return "\n".join(p)


def corner() -> str:
    """Corner flourish (top-left orientation; rotate via CSS for other corners)."""
    p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300" fill="none" '
         'stroke="currentColor" stroke-width="4" stroke-linecap="round">']
    p.append('<path d="M10,290 L10,60 Q10,10 60,10 L290,10"/>')
    p.append('<path d="M30,290 L30,75 Q30,30 75,30 L290,30" stroke-width="2"/>')
    p.append('<path d="M60,60 Q120,70 130,130 Q70,120 60,60 Z" fill="currentColor" stroke="none"/>')
    for i, (x, y) in enumerate(((160, 30), (200, 30), (240, 30), (30, 160), (30, 200), (30, 240))):
        p.append(f'<circle cx="{x}" cy="{y}" r="{6 - i % 3}" fill="currentColor" stroke="none"/>')
    p.append("</svg>")
    return "\n".join(p)


# ---------------------------------------------------------------- silhouette painting (decorative architecture only)

def _f(v: float) -> str:
    return f"{v:.1f}"


def _shikhar(cx: float, base: float, w: float, h: float, dhaja: bool = False) -> list[str]:
    """Nagara shikhar: convex tapering tower with bhumi-amalaka ribs, amalaka, kalash and (optionally) a dhaja."""
    body_h = h * .86
    top = base - body_h
    half = lambda t: w / 2 * (1 - .74 * t ** 2.1)  # noqa: E731  convex taper, wide shoulders
    n = 28
    left = [(cx - half(i / n), base - body_h * i / n) for i in range(n + 1)]
    right = [(cx + half(i / n), base - body_h * i / n) for i in range(n, -1, -1)]
    pts = " ".join(f"{_f(x)},{_f(y)}" for x, y in left + right)
    p = [f'<polygon points="{pts}"/>']
    for t in (.2, .4, .58, .74):
        p.append(f'<rect x="{_f(cx - half(t) - w * .025)}" y="{_f(base - body_h * t - w * .018)}" '
                 f'width="{_f(2 * half(t) + w * .05)}" height="{_f(w * .036)}" rx="{_f(w * .015)}"/>')
    am = top - w * .04
    p.append(f'<ellipse cx="{_f(cx)}" cy="{_f(am)}" rx="{_f(w * .19)}" ry="{_f(w * .05)}"/>')
    k = am - w * .045
    p.append(f'<rect x="{_f(cx - w * .035)}" y="{_f(k - w * .03)}" width="{_f(w * .07)}" height="{_f(w * .05)}"/>')
    p.append(f'<ellipse cx="{_f(cx)}" cy="{_f(k - w * .07)}" rx="{_f(w * .07)}" ry="{_f(w * .065)}"/>')
    tip = k - w * .17
    p.append(f'<path d="M{_f(cx)},{_f(tip - w * .05)} L{_f(cx + w * .028)},{_f(tip + w * .03)} L{_f(cx - w * .028)},{_f(tip + w * .03)} Z"/>')
    if dhaja:
        pole_top = tip - h * .2
        p.append(f'<rect x="{_f(cx - 1.8)}" y="{_f(pole_top)}" width="3.6" height="{_f(tip - pole_top)}"/>')
        p.append(f'<path d="M{_f(cx + 1.8)},{_f(pole_top)} Q{_f(cx + w * .3)},{_f(pole_top + h * .02)} '
                 f'{_f(cx + w * .46)},{_f(pole_top + h * .08)} Q{_f(cx + w * .26)},{_f(pole_top + h * .07)} '
                 f'{_f(cx + 1.8)},{_f(pole_top + h * .11)} Z"/>')
    return p


def _dome(cx: float, base: float, r: float) -> list[str]:
    drum = r * .35
    return [f'<rect x="{_f(cx - r * .9)}" y="{_f(base - drum)}" width="{_f(r * 1.8)}" height="{_f(drum)}"/>',
            f'<path d="M{_f(cx - r)},{_f(base - drum)} C{_f(cx - r)},{_f(base - drum - r * 1.2)} {_f(cx - r * .2)},'
            f'{_f(base - drum - r * 1.25)} {_f(cx)},{_f(base - drum - r * 1.45)} C{_f(cx + r * .2)},{_f(base - drum - r * 1.25)} '
            f'{_f(cx + r)},{_f(base - drum - r * 1.2)} {_f(cx + r)},{_f(base - drum)} Z"/>',
            f'<ellipse cx="{_f(cx)}" cy="{_f(base - drum - r * 1.55)}" rx="{_f(r * .1)}" ry="{_f(r * .12)}"/>',
            f'<rect x="{_f(cx - 1.2)}" y="{_f(base - drum - r * 1.85)}" width="2.4" height="{_f(r * .3)}"/>']


def _chhatri(cx: float, base: float, w: float) -> list[str]:
    """Open pavilion: four pillars under a small dome — the gaps keep the silhouette airy."""
    ph = w * .75
    p = [f'<rect x="{_f(cx - w * .62)}" y="{_f(base - w * .12)}" width="{_f(w * 1.24)}" height="{_f(w * .12)}"/>']
    for i in range(4):
        x = cx - w / 2 + i * (w - w * .09) / 3
        p.append(f'<rect x="{_f(x)}" y="{_f(base - ph)}" width="{_f(w * .09)}" height="{_f(ph - w * .12)}"/>')
    p.append(f'<rect x="{_f(cx - w * .6)}" y="{_f(base - ph - w * .1)}" width="{_f(w * 1.2)}" height="{_f(w * .1)}"/>')
    return p + _dome(cx, base - ph - w * .1, w * .42)


def _colonnade(x0: float, x1: float, base: float, h: float, bay: float) -> str:
    """Pillared parikrama wall with arched openings (even-odd holes)."""
    d = [f"M{_f(x0)},{_f(base)} L{_f(x0)},{_f(base - h)} L{_f(x1)},{_f(base - h)} L{_f(x1)},{_f(base)} Z"]
    n = max(1, int((x1 - x0) // bay))
    bw = (x1 - x0) / n
    for i in range(n):
        a, b = x0 + i * bw + bw * .2, x0 + (i + 1) * bw - bw * .2
        spring, apex = base - h * .55, base - h * .78
        d.append(f"M{_f(a)},{_f(base - h * .12)} L{_f(a)},{_f(spring)} Q{_f(a)},{_f(apex)} {_f((a + b) / 2)},{_f(apex - h * .04)} "
                 f"Q{_f(b)},{_f(apex)} {_f(b)},{_f(spring)} L{_f(b)},{_f(base - h * .12)} Z")
    return f'<path fill-rule="evenodd" d="{" ".join(d)}"/>'


def _tree(cx: float, base: float, h: float, seed: int) -> list[str]:
    rnd = _rng(seed)
    p = [f'<path d="M{_f(cx - h * .025)},{_f(base)} L{_f(cx - h * .012)},{_f(base - h * .55)} L{_f(cx + h * .012)},'
         f'{_f(base - h * .55)} L{_f(cx + h * .025)},{_f(base)} Z"/>']
    for _ in range(9):
        r = h * (.14 + rnd() * .12)
        p.append(f'<circle cx="{_f(cx + (rnd() - .5) * h * .5)}" cy="{_f(base - h * (.55 + rnd() * .3))}" r="{_f(r)}"/>')
    return p


def _palm(cx: float, base: float, h: float, lean: float) -> list[str]:
    tx, ty = cx + lean * h, base - h
    p = [f'<path d="M{_f(cx - 5)},{_f(base)} Q{_f(cx + lean * h * .3)},{_f(base - h * .5)} {_f(tx - 2)},{_f(ty)} '
         f'L{_f(tx + 2)},{_f(ty)} Q{_f(cx + lean * h * .3 + 7)},{_f(base - h * .5)} {_f(cx + 5)},{_f(base)} Z"/>']
    for a0 in (-172, -145, -118, -92, -66, -38, -10, 12):
        a = math.radians(a0)
        droop = h * .1 * (1 - abs(math.sin(a)))
        ex, ey = tx + math.cos(a) * h * .42, ty + math.sin(a) * h * .2 + droop + h * .08
        mx, my = tx + math.cos(a) * h * .2, ty + math.sin(a) * h * .16 - h * .03
        p.append(f'<path d="M{_f(tx)},{_f(ty)} Q{_f(mx)},{_f(my - h * .06)} {_f(ex)},{_f(ey)} '
                 f'Q{_f(mx)},{_f(my + h * .035)} {_f(tx)},{_f(ty + 5)} Z"/>')
    return p


def _rng(seed: int):
    state = [seed * 2654435761 % 2**32 or 1]

    def nxt() -> float:
        state[0] = (1103515245 * state[0] + 12345) % 2**31
        return state[0] / 2**31
    return nxt


def mandir_skyline() -> str:
    """A grand shikharbaddha mandir on its jagati (1400×600, base on the bottom edge).
    Purely decorative architecture — never a depiction of Bhagwan or the Gurus."""
    W, H, cx, s = 1400, 600, 700, 1.0
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax meet" fill="currentColor">']
    plinth = H
    p.append(f'<rect x="{cx - 640 * s}" y="{plinth - 16}" width="{1280 * s}" height="16"/>')
    p.append(f'<rect x="{cx - 600 * s}" y="{plinth - 44}" width="{1200 * s}" height="28"/>')
    body = plinth - 44
    p.append(_colonnade(cx - 540 * s, cx + 540 * s, body, 104, 54))
    top = body - 104
    p.append(f'<rect x="{cx - 556 * s}" y="{top - 12}" width="{1112 * s}" height="12"/>')
    top -= 12
    for dx, w, h in ((450, 100, 170), (270, 140, 250)):
        for sg in (-1, 1):
            p += _shikhar(cx + sg * dx * s, top, w * s, h * s)
    for dx, r in ((360, 46), (150, 58)):
        for sg in (-1, 1):
            p += _dome(cx + sg * dx * s, top, r * s)
    for sg in (-1, 1):
        p += _shikhar(cx + sg * 72 * s, top, 92 * s, 215 * s)
    p += _shikhar(cx, top, 176 * s, 350 * s, dhaja=True)
    p.append("</svg>")
    return "\n".join(p)


def ground_skyline() -> str:
    """Foreground band: parikrama colonnade, chhatris, trees and palms (2560×190, base on the bottom edge)."""
    W, H = 2560, 190
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice" fill="currentColor">']
    p.append(f'<rect x="0" y="{H - 14}" width="{W}" height="14"/>')
    p.append(_colonnade(0, W, H - 14, 58, 60))
    for x in (130, 400, 720, 1840, 2160, 2430):
        p += _chhatri(x, H - 72, 48)
    for x, h, seed in ((40, 120, 1), (560, 96, 2), (2000, 104, 3), (2530, 128, 4)):
        p += _tree(x, H - 8, h, seed)
    for x, h, lean in ((270, 175, .12), (880, 130, -.1), (1690, 140, .1), (2300, 180, -.12)):
        p += _palm(x, H - 8, h, lean)
    p.append("</svg>")
    return "\n".join(p)


def far_skyline() -> str:
    """Far layer: soft hills with distant shikhars and trees for atmospheric depth (2560×300)."""
    W, H = 2560, 300
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice" fill="currentColor">']
    d = [f"M0,{H} L0,190"]
    rnd = _rng(7)
    x = 0
    while x < W:
        nx = x + 180 + rnd() * 160
        d.append(f"Q{_f((x + nx) / 2)},{_f(120 + rnd() * 90)} {_f(nx)},{_f(170 + rnd() * 50)}")
        x = nx
    d.append(f"L{W},{H} Z")
    p.append(f'<path d="{" ".join(d)}"/>')
    for x, w, h in ((380, 60, 120), (470, 40, 80), (2060, 70, 130), (2150, 44, 86), (1180, 36, 60), (1400, 30, 50)):
        p += _shikhar(x, 215, w, h)
    for i in range(26):
        p += _tree(40 + i * 98 + rnd() * 40, H - 20, 60 + rnd() * 50, 20 + i)
    p.append("</svg>")
    return "\n".join(p)


def birds() -> str:
    """A loose flock (mask)."""
    rnd = _rng(11)
    p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 220" fill="currentColor">']
    for i in range(14):
        x, y = 20 + i * 40 + rnd() * 30, 40 + math.sin(i * .7) * 50 + rnd() * 40
        sc = .5 + rnd() * .7
        p.append(f'<path transform="translate({_f(x)},{_f(y)}) scale({sc:.2f})" d="M-14,-2 Q-7,-9 0,1 Q7,-9 14,-2 '
                 'Q7,-5 0,5 Q-7,-5 -14,-2 Z"/>')
    p.append("</svg>")
    return "\n".join(p)


def generate() -> list[str]:
    out = ASSETS / "ornaments"
    out.mkdir(parents=True, exist_ok=True)
    files = {"lotus-mandala.svg": lotus_mandala(), "divider.svg": divider(), "jali.svg": jali(),
             "corner.svg": corner(), "toran.svg": toran(), "diya.svg": diya(), "morpankh.svg": morpankh(),
             "soundwaves.svg": soundwaves(), "flower.svg": flower(), "singhasan-sample.svg": singhasan(480, 680, "s")["svg"],
             "mandir-skyline.svg": mandir_skyline(), "ground-skyline.svg": ground_skyline(),
             "far-skyline.svg": far_skyline(), "birds.svg": birds()}
    jh = jharokha()
    files.update({"jharokha-window.svg": jh["window"], "jharokha-frame.svg": jh["frame"]})
    files.update({name: kamal_talai(w, h, prof, seed=11) for name, (w, h, prof) in KAMAL_TALAI_PROFILES.items()})
    for name, svg in files.items():
        (out / name).write_text(svg, encoding="utf-8")
    return [str(out / n) for n in files]


# ---------------------------------------------------------------- singhasan (generated per bay size)

def _arch_points(x0: float, x1: float, spring_y: float, apex_y: float, n: int) -> list[tuple[float, float]]:
    pts = []
    for i in range(n + 1):
        t = i / n
        f = math.sqrt(max(0.0, 1 - (2 * t - 1) ** 2))
        pts.append((x0 + t * (x1 - x0), spring_y - (spring_y - apex_y) * f))
    return pts


def singhasan(w: float, h: float, uid: str) -> dict:
    """Traditional carved singhasan frame (pillars, multifoil cusped arch, cornice, kalash, stepped base).

    Returns {"svg": overlay markup sized w×h, "opening": (x, y, w, h), "clip": CSS path() for the opening in
    opening-local coordinates}. Drawn at the exact bay size so ornament proportions never distort.
    """
    P = round(w * 0.115, 2)
    base_h = h * 0.12
    yb = h - base_h
    corn_top, corn_bot = h * 0.075, h * 0.115
    cap_y, apex = h * 0.34, h * 0.15
    pts = _arch_points(P, w - P, cap_y, apex, 9)
    chord = math.dist(pts[0], pts[1])
    r = chord * 0.62
    arch = " ".join(f"A{r:.1f},{r:.1f} 0 0 1 {x:.1f},{y:.1f}" for x, y in pts[1:])
    opening = f"M{P},{yb:.1f} L{P},{cap_y:.1f} {arch} L{w - P},{yb:.1f} Z"
    ox, oy, ow, oh = P, apex - r * 0.2, w - 2 * P, yb - (apex - r * 0.2)

    def local(d: str) -> str:
        # translate absolute path coords into opening-local coords (pairs "x,y")
        return re.sub(r"(-?[\d.]+),(-?[\d.]+)",
                      lambda m: f"{float(m.group(1)) - ox:.1f},{float(m.group(2)) - oy:.1f}", d)

    g = f"gold-{uid}"
    gd = f"golddk-{uid}"
    shade = f"shade-{uid}"
    clip = f"open-{uid}"
    s = [f'<svg class="singhasan" width="{w:.0f}" height="{h:.0f}" viewBox="0 0 {w:.1f} {h:.1f}" '
         'xmlns="http://www.w3.org/2000/svg">',
         "<defs>",
         f'<linearGradient id="{g}" x1="0" y1="0" x2="0.35" y2="1"><stop offset="0" stop-color="#fff3c2"/>'
         '<stop offset=".28" stop-color="#f1c45c"/><stop offset=".55" stop-color="#b98322"/>'
         '<stop offset=".8" stop-color="#e8b84c"/><stop offset="1" stop-color="#8a5a12"/></linearGradient>',
         f'<linearGradient id="{gd}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c8922e"/>'
         '<stop offset="1" stop-color="#6e450c"/></linearGradient>',
         f'<linearGradient id="{shade}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity=".45"/>'
         '<stop offset=".25" stop-color="#000" stop-opacity="0"/></linearGradient>',
         f'<clipPath id="{clip}"><path d="{opening}"/></clipPath>',
         "</defs>",
         # inner shadow at the top of the opening (depth)
         f'<rect x="{ox:.1f}" y="{oy:.1f}" width="{ow:.1f}" height="{oh:.1f}" fill="url(#{shade})" clip-path="url(#{clip})"/>',
         # carved back panel with the arch cut out
         f'<path fill-rule="evenodd" fill="url(#{g})" d="M0,{corn_bot:.1f} H{w:.1f} V{yb:.1f} H0 Z {opening}"/>',
         f'<path d="{opening}" fill="none" stroke="#6e450c" stroke-width="{w * 0.012:.1f}"/>',
         f'<path d="{opening}" fill="none" stroke="#fff1c0" stroke-opacity=".7" stroke-width="{w * 0.004:.1f}" '
         f'transform="translate(0,{w * 0.008:.1f})"/>']
    # pillars: bands, capital, base
    for px in (0, w - P):
        s.append(f'<rect x="{px + P * 0.12:.1f}" y="{cap_y:.1f}" width="{P * 0.76:.1f}" height="{yb - cap_y:.1f}" '
                 f'fill="url(#{gd})" opacity=".35"/>')
        y = cap_y + h * 0.05
        while y < yb - h * 0.04:
            s.append(f'<rect x="{px + P * 0.06:.1f}" y="{y:.1f}" width="{P * 0.88:.1f}" height="{h * 0.012:.1f}" '
                     f'rx="{h * 0.006:.1f}" fill="url(#{g})" stroke="#6e450c" stroke-width="1"/>')
            s.append(f'<circle cx="{px + P / 2:.1f}" cy="{y + h * 0.035:.1f}" r="{P * 0.16:.1f}" fill="#fff0bd" '
                     f'stroke="#8a5a12" stroke-width="1.5"/>')
            y += h * 0.085
        s.append(f'<path d="M{px - P * 0.05:.1f},{cap_y:.1f} h{P * 1.1:.1f} l{-P * 0.12:.1f},{-h * 0.045:.1f} '
                 f'h{-P * 0.86:.1f} Z" fill="url(#{g})" stroke="#6e450c" stroke-width="1.5"/>')
    # spandrel rosettes
    for cx in (w * 0.2, w * 0.8):
        cy = (corn_bot + cap_y) / 2 - h * 0.03
        rr = min(w * 0.045, h * 0.04)
        for k in range(8):
            a = math.radians(k * 45)
            s.append(f'<ellipse cx="{cx + rr * 0.6 * math.cos(a):.1f}" cy="{cy + rr * 0.6 * math.sin(a):.1f}" '
                     f'rx="{rr * 0.42:.1f}" ry="{rr * 0.22:.1f}" transform="rotate({k * 45} '
                     f'{cx + rr * 0.6 * math.cos(a):.1f} {cy + rr * 0.6 * math.sin(a):.1f})" fill="#fff0bd" '
                     'stroke="#8a5a12" stroke-width="1"/>')
        s.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rr * 0.28:.1f}" fill="#a3262a" stroke="#fff0bd" stroke-width="1.5"/>')
    # cornice with scalloped lower edge and rosette row
    s.append(f'<rect x="{-w * 0.01:.1f}" y="{corn_top:.1f}" width="{w * 1.02:.1f}" height="{corn_bot - corn_top:.1f}" '
             f'fill="url(#{g})" stroke="#6e450c" stroke-width="2"/>')
    n = max(8, int(w / 34))
    step = w / n
    for i in range(n):
        x = i * step
        s.append(f'<path d="M{x:.1f},{corn_bot:.1f} a{step / 2:.1f},{step / 3:.1f} 0 0 0 {step:.1f},0" '
                 'fill="#d9a441" stroke="#6e450c" stroke-width="1"/>')
        s.append(f'<circle cx="{x + step / 2:.1f}" cy="{(corn_top + corn_bot) / 2:.1f}" r="{(corn_bot - corn_top) * 0.22:.1f}" '
                 'fill="#fff0bd" stroke="#8a5a12" stroke-width="1"/>')
    # kalash finial + pillar pinnacles
    kx, kr = w / 2, min(w * 0.05, h * 0.03)
    s.append(f'<path d="M{kx - kr * 1.6:.1f},{corn_top:.1f} Q{kx},{corn_top - kr * 1.2:.1f} {kx + kr * 1.6:.1f},{corn_top:.1f} Z" '
             f'fill="url(#{g})" stroke="#6e450c" stroke-width="1.5"/>')
    s.append(f'<circle cx="{kx:.1f}" cy="{corn_top - kr * 1.5:.1f}" r="{kr:.1f}" fill="url(#{g})" stroke="#6e450c" stroke-width="1.5"/>')
    s.append(f'<path d="M{kx - kr * 0.35:.1f},{corn_top - kr * 2.3:.1f} L{kx},{corn_top - kr * 3.6:.1f} '
             f'L{kx + kr * 0.35:.1f},{corn_top - kr * 2.3:.1f} Z" fill="#fff0bd" stroke="#8a5a12" stroke-width="1"/>')
    for px in (P / 2, w - P / 2):
        s.append(f'<path d="M{px - P * 0.35:.1f},{corn_top:.1f} Q{px},{corn_top - P * 0.6:.1f} {px + P * 0.35:.1f},{corn_top:.1f} Z" '
                 f'fill="url(#{g})" stroke="#6e450c" stroke-width="1.5"/>')
    # stepped base
    tiers = [(0, 0.0, 0.035), (w * 0.03, 0.035, 0.075), (-w * 0.015, 0.075, 0.12)]
    for inset, t0, t1 in tiers:
        s.append(f'<rect x="{inset:.1f}" y="{yb + h * t0:.1f}" width="{w - 2 * inset:.1f}" height="{h * (t1 - t0):.1f}" '
                 f'fill="url(#{g})" stroke="#6e450c" stroke-width="1.5"/>')
    n = max(6, int(w / 46))
    for i in range(n):
        cx = w * 0.03 + (w * 0.94) * (i + 0.5) / n
        s.append(f'<circle cx="{cx:.1f}" cy="{yb + h * 0.055:.1f}" r="{h * 0.011:.1f}" fill="#a3262a" '
                 'stroke="#fff0bd" stroke-width="1.2"/>')
    s.append("</svg>")
    return {"svg": "".join(s), "opening": (round(ox, 1), round(oy, 1), round(ow, 1), round(oh, 1)),
            "clip": f"path('{local(opening)}')"}


# ---------------------------------------------------------------- festive motifs (full colour)

def toran() -> str:
    """Repeating marigold-and-mango-leaf garland tile (400×120) for festive top borders."""
    p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 120" width="400" height="120">',
         '<defs><radialGradient id="mg" cx=".4" cy=".35" r=".7"><stop offset="0" stop-color="#ffd25e"/>'
         '<stop offset=".55" stop-color="#f39a1d"/><stop offset="1" stop-color="#c85a0c"/></radialGradient>'
         '<linearGradient id="lf" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5fa83a"/>'
         '<stop offset="1" stop-color="#1f5e22"/></linearGradient></defs>',
         '<path d="M0,10 Q100,62 200,10 Q300,62 400,10" fill="none" stroke="#7a4a12" stroke-width="2"/>']

    def q(t, x0, x1):
        x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * (x0 + 100) + t * t * x1
        y = (1 - t) ** 2 * 10 + 2 * (1 - t) * t * 62 + t * t * 10
        return x, y

    def flower(x, y, r=10):
        return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="url(#mg)"/>'
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 0.55:.1f}" fill="none" stroke="#c85a0c" stroke-width="1.2" opacity=".7"/>'
                f'<circle cx="{x - r * 0.3:.1f}" cy="{y - r * 0.3:.1f}" r="{r * 0.18:.1f}" fill="#fff3b0" opacity=".8"/>')

    for x0 in (0, 200):
        for i in range(1, 10, 2):
            x, y = q(i / 10, x0, x0 + 200)
            p.append(f'<path d="M{x:.1f},{y + 4:.1f} q-7,22 0,38 q7,-16 0,-38 Z" fill="url(#lf)"/>')
        for i in range(0, 11):
            x, y = q(i / 10, x0, x0 + 200)
            p.append(flower(x, y))
    for x in (0, 200, 400):
        for k in range(3):
            p.append(flower(x, 26 + k * 20, 9))
        p.append(f'<path d="M{x},{86} q-9,14 0,30 q9,-14 0,-30 Z" fill="url(#lf)"/>')
    p.append("</svg>")
    return "\n".join(p)


def diya() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
<defs>
 <radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffe7a0" stop-opacity=".9"/>
  <stop offset=".35" stop-color="#ffb347" stop-opacity=".35"/><stop offset="1" stop-color="#ff8a00" stop-opacity="0"/></radialGradient>
 <radialGradient id="flame" cx=".5" cy=".7" r=".6"><stop offset="0" stop-color="#ffffff"/><stop offset=".3" stop-color="#fff2a8"/>
  <stop offset=".65" stop-color="#ffb22e"/><stop offset="1" stop-color="#e2540a"/></radialGradient>
 <linearGradient id="clay" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d9773a"/><stop offset="1" stop-color="#7a2e10"/></linearGradient>
</defs>
<circle cx="100" cy="100" r="96" fill="url(#glow)"/>
<path d="M100,40 C84,70 86,96 100,108 C114,96 116,70 100,40 Z" fill="url(#flame)"/>
<path d="M30,118 Q100,104 170,118 Q160,168 100,172 Q40,168 30,118 Z" fill="url(#clay)"/>
<path d="M30,118 Q100,104 170,118 Q100,132 30,118 Z" fill="#f0b45a"/>
<path d="M44,140 Q100,152 156,140" fill="none" stroke="#ffd27a" stroke-width="3" stroke-dasharray="2 9" stroke-linecap="round"/>
<path d="M170,118 l20,-10 -6,16 Z" fill="#a8461b"/>
</svg>"""


def morpankh() -> str:
    """Stylised peacock feather (Janmashtami)."""
    p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 600">',
         '<defs><linearGradient id="barb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2fa36b"/>'
         '<stop offset=".6" stop-color="#7fb34a"/><stop offset="1" stop-color="#c9a33a"/></linearGradient></defs>']
    for i in range(70):
        y = 70 + i * 7.5
        span = 62 * math.exp(-((y - 140) / 260) ** 2) + 8
        for sgn in (-1, 1):
            p.append(f'<path d="M80,{y:.1f} Q{80 + sgn * span * 0.6:.1f},{y - 18:.1f} {80 + sgn * span:.1f},{y - 30:.1f}" '
                     f'fill="none" stroke="url(#barb)" stroke-width="1.6" opacity="{0.55 + 0.4 * (i < 40):.2f}"/>')
    p.append('<path d="M80,600 Q76,330 80,70" fill="none" stroke="#d9c27a" stroke-width="3"/>')
    for rx, ry, col in ((46, 60, "#c8a23a"), (38, 50, "#2f8f4e"), (29, 39, "#1aa3a3"), (19, 27, "#1b2f8a"), (10, 15, "#0b1240")):
        p.append(f'<ellipse cx="80" cy="120" rx="{rx}" ry="{ry}" fill="{col}"/>')
    p.append("</svg>")
    return "\n".join(p)


def soundwaves() -> str:
    """Soft sound-wave ribbons (kirtan). Used as a mask tinted with the palette accent."""
    w, h = 1600, 240
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" fill="none" stroke="currentColor" '
         'stroke-linecap="round">']
    for k, (amp, freq, phase, sw, op) in enumerate(((70, 5, 0, 3, 1), (52, 6.5, 1.2, 2.2, .8), (36, 8, 2.1, 1.6, .6),
                                                    (88, 3.5, .6, 1.4, .45), (24, 11, .3, 1.2, .5))):
        pts = []
        for i in range(0, w + 1, 8):
            env = math.exp(-((i - w / 2) / (w * 0.3)) ** 2)
            y = h / 2 + amp * env * math.sin(i / w * freq * 2 * math.pi + phase)
            pts.append(f"{i},{y:.1f}")
        p.append(f'<polyline points="{" ".join(pts)}" stroke-width="{sw}" opacity="{op}"/>')
    p.append("</svg>")
    return "\n".join(p)


def flower() -> str:
    """Five-petal yellow flower (Vasant / festive scatter)."""
    p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">',
         '<defs><radialGradient id="pt" cx=".5" cy=".9" r=".9"><stop offset="0" stop-color="#ffb000"/>'
         '<stop offset="1" stop-color="#fff07a"/></radialGradient></defs>']
    for k in range(5):
        p.append(f'<ellipse cx="50" cy="28" rx="15" ry="24" fill="url(#pt)" transform="rotate({k * 72} 50 50)"/>')
    p.append('<circle cx="50" cy="50" r="10" fill="#d9560b"/></svg>')
    return "\n".join(p)


def jharokha(w: float = 440, h: float = 600) -> dict:
    """Gilt jharokha window for a guru portrait: multifoil cusped arch opening, double keyline, slim capitals,
    plinth and kalash finial. Returns {"window": mask SVG (exactly w×h, the photo opening),
    "frame": mask SVG (padded by `pad` on each side, kalash rises above)}. Both are single-colour masks so the
    template colours them from the palette."""
    pad, top_pad = 40, 96
    spring, apex = h * 0.36, h * 0.045
    pts = _arch_points(0, w, spring, apex, 9)
    r = math.dist(pts[0], pts[1]) * 0.53
    arch = " ".join(f"A{r:.1f},{r:.1f} 0 0 1 {x:.1f},{y:.1f}" for x, y in pts[1:])
    opening = f"M0,{h:.1f} L0,{spring:.1f} {arch} L{w:.1f},{h:.1f} Z"
    window = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" preserveAspectRatio="none">'
              f'<path d="{opening}"/></svg>')
    o = 22
    outer_pts = _arch_points(-o, w + o, spring, apex - o - 8, 48)
    outer = (f"M{-o},{h + 4:.1f} L{-o},{spring:.1f} " + " ".join(f"L{x:.1f},{y:.1f}" for x, y in outer_pts[1:])
             + f" L{w + o},{h + 4:.1f}")
    ax, ay = w / 2, apex - o - 8
    f = ['<svg xmlns="http://www.w3.org/2000/svg" '
         f'viewBox="{-pad} {-top_pad} {w + 2 * pad:.0f} {h + top_pad + pad:.0f}">',
         f'<path d="{opening}" fill="none" stroke="#000" stroke-width="7"/>',
         f'<path d="{outer}" fill="none" stroke="#000" stroke-width="3.5"/>']
    for x in (-o - 10, w + o - 18):  # capitals at the spring line, bridging both keylines
        f.append(f'<path d="M{x:.1f},{spring - 14:.1f} h28 l-4,10 h-20 Z M{x + 6:.1f},{spring - 4:.1f} h16 v8 h-16 Z"/>')
    for i, (dx, sz) in enumerate(((0, 5), (-40, 3.5), (40, 3.5))):  # bindu dots under the apex cusp
        f.append(f'<path d="M{ax + dx:.1f},{apex + 22 + (8 if i else 0) - sz:.1f} l{sz},{sz} l-{sz},{sz} l-{sz},-{sz} Z"/>')
    f += [f'<rect x="{-o - 12}" y="{h + 4:.1f}" width="{w + 2 * o + 24:.1f}" height="10" rx="3"/>',
          f'<rect x="{-o - 2}" y="{h + 18:.1f}" width="{w + 2 * o + 4:.1f}" height="5" rx="2"/>',
          # kalash finial: lotus base, pot, mouth, coconut point
          f'<path d="M{ax - 26:.1f},{ay + 2:.1f} Q{ax},{ay - 14:.1f} {ax + 26:.1f},{ay + 2:.1f} Z"/>',
          f'<ellipse cx="{ax:.1f}" cy="{ay - 26:.1f}" rx="15" ry="14"/>',
          f'<rect x="{ax - 10:.1f}" y="{ay - 46:.1f}" width="20" height="7" rx="2"/>',
          f'<path d="M{ax - 7:.1f},{ay - 46:.1f} Q{ax},{ay - 82:.1f} {ax + 7:.1f},{ay - 46:.1f} Z"/>',
          "</svg>"]
    return {"window": window, "frame": "\n".join(f)}


# ---------------------------------------------------------------- kamal talai (lotus pond pichwai)

def _kt_petal(bx: float, by: float, length: float, width: float, angle: float) -> str:
    """Pointed lotus petal rising from (bx, by), tilted `angle` degrees from vertical."""
    a = math.radians(angle)
    ux, uy = math.sin(a), -math.cos(a)
    px, py = -uy, ux
    tx, ty = bx + ux * length, by + uy * length
    c1 = (bx + ux * length * .45 + px * width, by + uy * length * .45 + py * width)
    c2 = (bx + ux * length * .45 - px * width, by + uy * length * .45 - py * width)
    return (f"M{_f(bx)},{_f(by)} Q{_f(c1[0])},{_f(c1[1])} {_f(tx)},{_f(ty)} "
            f"Q{_f(c2[0])},{_f(c2[1])} {_f(bx)},{_f(by)}Z")


def _lotus_flower(cx: float, cy: float, s: float) -> list[str]:
    """Open lotus in side view (pichwai style): back petals filled at low opacity, front petals outlined."""
    back = [_kt_petal(cx, cy, 46 * s, 13 * s, a) for a in (-62, -34, 34, 62)]
    front = [_kt_petal(cx, cy, 52 * s, 15 * s, a) for a in (-18, 0, 18)]
    cup = (f"M{_f(cx - 30 * s)},{_f(cy - 6 * s)} Q{_f(cx)},{_f(cy + 16 * s)} {_f(cx + 30 * s)},{_f(cy - 6 * s)}")
    return ([f'<path d="{p}" fill-opacity=".38" stroke="#000" stroke-opacity=".8" stroke-width="3"/>' for p in back]
            + [f'<path d="{p}" fill-opacity=".72" stroke="#000" stroke-width="3.2"/>' for p in front]
            + [f'<path d="{cup}" fill="none" stroke="#000" stroke-width="3.2"/>'])


def _lotus_bud(cx: float, cy: float, s: float, tilt: float) -> list[str]:
    return [f'<path d="{_kt_petal(cx, cy, 44 * s, 12 * s, tilt)}" fill-opacity=".7" stroke="#000" stroke-width="3"/>',
            f'<path d="{_kt_petal(cx, cy, 30 * s, 9 * s, tilt - 24)}" fill-opacity=".4" stroke="#000" stroke-width="3"/>']


def _lotus_pad(cx: float, cy: float, rx: float, nxt) -> list[str]:
    """Lotus pad in perspective (flattened ellipse) with a notch and radiating veins."""
    ry = rx * (0.26 + 0.1 * nxt())
    rot = (nxt() - .5) * 14
    out = [f'<g transform="rotate({rot:.1f} {_f(cx)} {_f(cy)})">',
           f'<path d="M{_f(cx)},{_f(cy)} L{_f(cx - rx * .18)},{_f(cy + ry)} A{_f(rx)},{_f(ry)} 0 1 1 '
           f'{_f(cx + rx * .18)},{_f(cy + ry)} Z" fill-opacity=".3" stroke="#000" stroke-opacity=".85" '
           f'stroke-width="3"/>']
    for k in range(7):
        t = math.pi * (0.08 + 0.84 * k / 6)
        out.append(f'<path d="M{_f(cx)},{_f(cy)} L{_f(cx - math.cos(t) * rx * .86)},{_f(cy - math.sin(t) * ry * .8)}" '
                   f'stroke="#000" stroke-opacity=".4" stroke-width="3"/>')
    out.append("</g>")
    return out


def kamal_talai(w: float, h: float, profile: list[tuple[float, float]], seed: int = 7,
                baseline: float | None = None) -> str:
    """Lotus-pond pichwai mask (single colour, alpha = tone): stems rise from a water line; open flowers, buds and
    pads at heights following `profile` [(x_frac, max_height_frac)] so the pond can frame a darshan (low where the
    hero stands, tall at the wings). A far layer (smaller, dimmer) sits behind a near layer for depth."""
    nxt = _rng(seed)
    base = h - 24 if baseline is None else baseline
    xs, hs = zip(*profile)

    def max_h(xf: float) -> float:
        for i in range(len(xs) - 1):
            if xs[i] <= xf <= xs[i + 1]:
                t = (xf - xs[i]) / max(1e-6, xs[i + 1] - xs[i])
                t = t * t * (3 - 2 * t)
                return (hs[i] + (hs[i + 1] - hs[i]) * t) * h
        return hs[-1] * h

    def layer(scale: float, step: float, opacity: float, hmul: float) -> list[str]:
        g = [f'<g opacity="{opacity}" fill="#000" stroke-linecap="round" stroke-linejoin="round">']
        x = -20 + nxt() * step
        while x < w + 20:
            top = max_h(min(1, max(0, x / w))) * hmul * (0.62 + 0.38 * nxt())
            kind = nxt()
            lean = (nxt() - .5) * 0.5 * top
            tx, ty = x + lean, base - top
            stem = (f'<path d="M{_f(x)},{_f(base)} Q{_f(x - lean * .4)},{_f(base - top * .55)} {_f(tx)},{_f(ty)}" '
                    f'fill="none" stroke="#000" stroke-opacity=".75" stroke-width="{max(3, 4 * scale):.1f}"/>')
            if kind < 0.5:
                g += [stem, *_lotus_flower(tx, ty, scale * (0.8 + 0.4 * nxt()))]
            elif kind < 0.72:
                g += [stem, *_lotus_bud(tx, ty, scale * (0.8 + 0.3 * nxt()), (nxt() - .5) * 30)]
            else:
                g += [stem.replace('stroke-opacity=".75"', 'stroke-opacity=".6"'),
                      *_lotus_pad(tx, ty, 46 * scale * (0.8 + 0.5 * nxt()), nxt)]
            x += step * (0.7 + 0.6 * nxt())
        g.append("</g>")
        return g

    water = [f'<path d="M{_f(x0)},{_f(base + dy)} h{_f(lw)}" stroke="#000" stroke-opacity=".35" stroke-width="3" '
             f'stroke-linecap="round"/>'
             for x0, dy, lw in ((nxt() * w, 6 + nxt() * 14, 60 + nxt() * 160) for _ in range(int(w / 55)))]
    floats = []
    for _ in range(int(w / 140)):
        floats += _lotus_pad(nxt() * w, base - 6 + nxt() * 10, 34 + nxt() * 30, nxt)
    body = (layer(0.62, 58, 0.45, 0.72) + floats + layer(1.0, 92, 1.0, 1.0)
            + ['<g fill="none">', *water, '</g>'])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" '
            f'height="{h:.0f}">' + "".join(body) + "</svg>")


KAMAL_TALAI_PROFILES = {
    # centre 2560×768: tall at the outer edges, low behind Thakorji (axis) and under the title, rising around
    # Swamishri's window — a V that points to the darshan.
    "kamal-talai-center.svg": (2560, 768, [(0, .58), (.045, .46), (.09, .12), (.33, .12), (.39, .44), (.44, .26),
                                            (.5, .16), (.56, .26), (.63, .44), (.68, .24), (.84, .24), (.93, .5),
                                            (1, .6)]),
    # side 1900×1080: tall around the darshan window (left third), low under the title column, rising at the edge.
    "kamal-talai-side.svg": (1900, 1080, [(0, .5), (.08, .44), (.14, .2), (.34, .2), (.41, .42), (.47, .2),
                                           (.9, .18), (1, .42)]),
}
