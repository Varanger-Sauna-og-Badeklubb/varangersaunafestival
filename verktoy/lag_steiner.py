#!/usr/bin/env python3
"""Lager skillelinjene med ovnssteiner (SVG) og skriver dem inn i static/stil.css,
mellom /* STEINER START */ og /* STEINER SLUTT */. Kjør: python3 verktoy/lag_steiner.py
Endre seed-tallene for å få en ny tilfeldig steinrekke."""
import math
import random
import urllib.parse
from pathlib import Path

CSS = Path(__file__).resolve().parent.parent / "static" / "stil.css"
H = 34
MORK = ['#221416', '#3B1E24', '#4A3A3E', '#6A5A5E', '#2E1A1E', '#55454A']
VARME = "fill='none' stroke='#B0213A' stroke-width='1.4' stroke-linecap='round'"


def blob(rng, cx, cy, rx, ry, rot, jit=0.14, n=9):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1 + rng.uniform(-jit, jit)
        x, y = rx * r * math.cos(a), ry * r * math.sin(a)
        if y > 0:
            y *= 0.72  # flatere underside
        rr = math.radians(rot)
        pts.append((cx + x * math.cos(rr) - y * math.sin(rr), cy + x * math.sin(rr) + y * math.cos(rr)))
    mid = [((pts[i][0] + pts[(i + 1) % n][0]) / 2, (pts[i][1] + pts[(i + 1) % n][1]) / 2) for i in range(n)]
    d = f"M{mid[-1][0]:.1f} {mid[-1][1]:.1f}"
    for i in range(n):
        d += f" Q{pts[i][0]:.1f} {pts[i][1]:.1f} {mid[i][0]:.1f} {mid[i][1]:.1f}"
    return d + "Z"


def varme(cx, topp, hoyder, svak=False):
    ut = []
    for dx, h in hoyder:
        ut.append(f"<path d='M{cx + dx:.1f} {topp:.1f} q2.4 -{h / 4:.1f} 0 -{h / 2:.1f} t0 -{h / 2:.1f}' {VARME}"
                  + (" opacity='.55'" if svak else "") + "/>")
    return ut


def rekke(rng, W, rmin, rmax):
    steiner, x = [], 0
    while True:
        rx = rng.uniform(rmin, rmax)
        if x + 2 * rx > W - 2:
            rx = (W - x) / 2 - 0.5
            if rx < 2.5:
                break
        ry = rx * rng.uniform(0.5, 0.75)
        cx = x + rx
        steiner.append([cx, H - 1 - ry * 0.75, rx, ry, rng.uniform(-10, 10), rng.choice(MORK)])
        x = cx + rx + rng.uniform(-2.5, 1.5)
        if x >= W - 3:
            break
    return steiner


def topper(steiner, antall, avstand):
    valgt = []
    for s in sorted(steiner, key=lambda s: s[1] - s[3]):
        if all(abs(s[0] - v[0]) > avstand for v in valgt):
            valgt.append(s)
        if len(valgt) == antall:
            break
    return valgt


def svg(W, el):
    return f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{H}' viewBox='0 0 {W} {H}'>{''.join(el)}</svg>"


def ovnssteiner(seed=11, W=300):
    rng = random.Random(seed)
    nedre = rekke(rng, W, 4, 13)
    ovre = []
    for i in range(1, len(nedre) - 1, 3):
        a, b = nedre[i], nedre[i + 1]
        if rng.random() < 0.6:
            rx = rng.uniform(4, 8.5); ry = rx * 0.62
            ovre.append([(a[0] + b[0]) / 2, min(a[1] - a[3], b[1] - b[3]) + ry * 0.35, rx, ry, rng.uniform(-15, 15), rng.choice(MORK)])
    el = []
    for cx, cy, rx, ry, rot, c in nedre + ovre:
        el.append(f"<path d='{blob(rng, cx, cy, rx, ry, rot)}' fill='{c}'/>")
        if rx > 6:
            el.append(f"<ellipse cx='{cx - rx * .32:.1f}' cy='{cy - ry * .38:.1f}' rx='{rx * .24:.1f}' ry='{ry * .15:.1f}' fill='white' opacity='.2'/>")
    for j, s in enumerate(topper(nedre + ovre, 3, 90)):
        el += varme(s[0], s[1] - s[3] - 2, ((-4, 11), (0, 14), (4, 10)) if j == 0 else ((-2.5, 9), (2.5, 11)), svak=j > 0)
    return svg(W, el), W


def tegnet(seed=4, W=320):
    """Bare omriss – lett og grafisk, på en tynn grunnlinje."""
    rng = random.Random(seed)
    steiner = rekke(rng, W, 3, 9)
    el = [f"<path d='M0 {H - 0.8} H{W}' stroke='#221416' stroke-width='1'/>"]
    for cx, cy, rx, ry, rot, _ in steiner:
        el.append(f"<path d='{blob(rng, cx, cy - 0.8, rx, ry, rot, jit=0.1)}' fill='#F6EFEF' stroke='#221416' stroke-width='1.1'/>")
    s = topper(steiner, 1, 999)[0]
    el += varme(s[0], s[1] - s[3] - 3, ((-3.5, 10), (0, 13), (3.5, 9)))
    return svg(W, el), W


def haug(seed=9, W=380):
    """En tynn linje med én liten steinhaug, som en badstuovn – rolig rytme."""
    rng = random.Random(seed)
    el = [f"<path d='M0 {H - 1} H{W}' stroke='#221416' stroke-width='1'/>"]
    x0, steiner = 56, []
    lag = [(5, 6.5, 0), (4, 5.5, 1), (2, 5, 2)]  # (antall, radius, høyde)
    for antall, r, niva in lag:
        bredde = antall * r * 1.75
        start = x0 - bredde / 2
        for i in range(antall):
            rx = r * rng.uniform(0.85, 1.15); ry = rx * rng.uniform(0.55, 0.7)
            cx = start + (i + 0.5) * (bredde / antall) + rng.uniform(-1, 1)
            cy = H - 1.5 - ry * 0.7 - niva * r * 0.95
            steiner.append((cx, cy, rx, ry, rng.uniform(-12, 12), rng.choice(MORK)))
    for cx, cy, rx, ry, rot, c in steiner:
        el.append(f"<path d='{blob(rng, cx, cy, rx, ry, rot)}' fill='{c}'/>")
        if rx > 5:
            el.append(f"<ellipse cx='{cx - rx * .3:.1f}' cy='{cy - ry * .38:.1f}' rx='{rx * .24:.1f}' ry='{ry * .15:.1f}' fill='white' opacity='.2'/>")
    topp = min(s[1] - s[3] for s in steiner) - 2
    el += varme(x0, topp, ((-5, 10), (0, 13), (5, 9)))
    return svg(W, el), W


def glor(seed=11, W=300):
    """Som ovnssteinene, men noen gløder i tyttebærrødt og gult."""
    tekst, W = ovnssteiner(seed, W)
    deler = tekst.split("<path d='M")
    farger = ['#B0213A', '#E8C87A', '#D8455C']
    steiner = [i for i, d in enumerate(deler) if i and "fill='#" in d and "stroke" not in d]
    gloende = {steiner[k]: farger[n] for n, k in enumerate((4, 11, 18)) if k < len(steiner)}
    ny = [deler[0]]
    for i, d in enumerate(deler[1:], 1):
        if i in gloende:
            gammel = d.split("fill='")[1][:7]
            d = d.replace(f"fill='{gammel}'", f"fill='{gloende[i]}'", 1)
        ny.append(d)
    return "<path d='M".join(ny), W


def ensfarget(seed=11, W=240, h=26):
    """Én farge, heldekkende – brukes som maske, så fargen settes i CSS.
    Varmen holder seg innenfor flisa, så den aldri treffer tekst."""
    rng = random.Random(seed)
    skala = h / 34
    steiner, x = [], 0
    while True:
        rx = rng.uniform(3.2, 10.4) * (skala / 0.8)
        if x + 2 * rx > W - 2:
            rx = (W - x) / 2 - 0.5
            if rx < 2:
                break
        ry = rx * rng.uniform(0.5, 0.75)
        cx = x + rx
        steiner.append([cx, h - 1 - ry * 0.75, rx, ry, rng.uniform(-10, 10)])
        x = cx + rx + rng.uniform(-2, 1.2)
        if x >= W - 3:
            break
    ovre = []
    for i in range(1, len(steiner) - 1, 3):
        a, b = steiner[i], steiner[i + 1]
        if rng.random() < 0.6:
            rx = rng.uniform(3.2, 6.8) * (skala / 0.8); ry = rx * 0.62
            ovre.append([(a[0] + b[0]) / 2, min(a[1] - a[3], b[1] - b[3]) + ry * 0.35, rx, ry, rng.uniform(-15, 15)])
    former = [blob(rng, cx, cy, rx, ry, rot) for cx, cy, rx, ry, rot in steiner + ovre]
    el = [f"<path d='{d}'/>" for d in former]
    # noen få steiner som kan gløde (eget lag, farges i CSS)
    store = sorted(range(len(steiner)), key=lambda i: -steiner[i][2])
    valgte_glod = sorted(store[1:8:3])
    glod_el = [f"<path d='{former[i]}'/>" for i in valgte_glod]
    strek = "fill='none' stroke='black' stroke-width='1.2' stroke-linecap='round'"
    valgt = []
    for s_ in sorted(steiner + ovre, key=lambda s_: s_[1] - s_[3]):
        if all(abs(s_[0] - v[0]) > 70 for v in valgt):
            valgt.append(s_)
        if len(valgt) == 2:
            break
    for j, (cx, cy, rx, ry, _) in enumerate(valgt):
        topp = cy - ry - 1.5
        maks = max(topp - 1, 4)  # aldri over flisas øvre kant
        for dx, hh in (((-3.2, .85), (0, 1), (3.2, .75)) if j == 0 else ((-2, .7), (2, .85))):
            hoyde = min(maks, 11) * hh
            el.append(f"<path d='M{cx + dx:.1f} {topp:.1f} q2 -{hoyde / 4:.1f} 0 -{hoyde / 2:.1f} t0 -{hoyde / 2:.1f}' {strek}/>")
    hode = f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{h}' viewBox='0 0 {W} {h}'>"
    return hode + "".join(el) + "</svg>", W, h, hode + "".join(glod_el) + "</svg>"


def uri(s):
    return "data:image/svg+xml," + urllib.parse.quote(s, safe=" '=:/,.-()").replace("#", "%23")


def main():
    varianter = {"stein": ovnssteiner(), "stein-strek": tegnet(), "stein-haug": haug(), "stein-glod": glor()}
    blokk = ["/* STEINER START – laget av verktoy/lag_steiner.py, ikke rediger for hånd */"]
    for navn, (s, W) in varianter.items():
        blokk.append(f'[data-strek="{navn}"] {{ --stein-bilde: url("{uri(s)}"); --stein-str: {W}px {H}px; }}')
    en, W, h, glod = ensfarget()
    blokk.append(f':root {{ --stein-en: url("{uri(en)}"); --stein-glod: url("{uri(glod)}"); --sl-str: {W}px {h}px; --sl-h: {h}px; }}')
    blokk.append("/* STEINER SLUTT */")
    css = CSS.read_text(encoding="utf-8")
    a, b = css.find("/* STEINER START"), css.find("/* STEINER SLUTT */")
    if a >= 0:
        css = css[:a] + "\n".join(blokk) + css[b + len("/* STEINER SLUTT */"):]
    else:
        css += "\n" + "\n".join(blokk) + "\n"
    CSS.write_text(css, encoding="utf-8")
    print("Skrev", len(varianter), "steinvarianter til", CSS.name)


if __name__ == "__main__":
    main()
