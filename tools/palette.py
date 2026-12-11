"""Gemeinsame Farbpalette des Spiels (nur Standardbibliothek).

Alle erzeugten Bilder werden auf PALETTE gezogen (`snap`), der Kerker-Shader zieht am Ende auch das fertige
Bild darauf (Nachschlagetabelle `assets/sprites/palette_lut.png`, `write_lut`). So hat das ganze Spiel
dieselben Farben, egal ob Kachel, Stable-Diffusion-Bild oder im Code gezeichnete Oberfläche.

Transparenz ist danach binär: halbtransparente Pixel (Schatten, Leuchten, Ausblenden im Tod) werden mit
einem 4x4-Bayer-Muster gerastert statt gemischt.

Die Palette selbst wurde einmal aus Screenshots abgeleitet:
    python3 tools/palette.py derive <screenshots...>   # schreibt PALETTE unten neu
Danach `python3 tools/generate_sprites.py`.
"""
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path

import pixel_image as pi

SIZE = 64
# Feste Farben, die k-means nicht verschieben darf: Oberfläche des Kerker-Stils (scripts/art_style.gd) und
# die häufigsten im Code gezeichneten Effektfarben (Feuer, Gold, Magie, Eis, Heilung, Lichtblitz)
ANCHORS = ['#0a0806', '#b8862e', '#efe4c8', '#e8c060', '#ffffff', '#ffd91f', '#ff8a1f', '#b07aff', '#4fa8ff',
           '#8fe0ff', '#ff3df0', '#24123a', '#4a2a6a', '#ff8a7a', '#9be66e', '#c8281e',
           # Graurampe für Mauern und Stein, sonst springen Zwischentöne auf Erdfarben
           '#202022', '#303034', '#404044', '#505056', '#626268', '#74747a', '#88888e', '#9e9ea4', '#b6b6ba']
MIN_GAP = 0.04  # Mindestabstand in OKLab, sonst verschwendet die Palette Plätze auf fast gleiche Farben

# PALETTE-START (von `derive` erzeugt)
PALETTE = [
    '#020202', '#0a0806', '#0e0612', '#120a16', '#0e120e', '#0a1e06', '#1a1a16', '#24123a',
    '#2e161a', '#202022', '#3a1a06', '#46220e', '#16226e', '#303034', '#1e3a22', '#223e22',
    '#4a2a6a', '#404044', '#4e3e1e', '#1e520a', '#6e320a', '#4e4a16', '#505056', '#823a0a',
    '#76461a', '#725a2a', '#167616', '#626268', '#9e521a', '#c8281e', '#1e76ae', '#8a6a36',
    '#74747a', '#927256', '#22920e', '#a66e32', '#c2722a', '#88888e', '#1ea622', '#ce6a5e',
    '#8a925a', '#a28a52', '#b8862e', '#b07aff', '#9e9ea4', '#be9a56', '#ff3df0', '#4fa8ff',
    '#82b2b2', '#b6aa86', '#ff8a1f', '#ff8a7a', '#b6b6ba', '#caba96', '#feae32', '#e8c060',
    '#deca9e', '#9be66e', '#e2ce9e', '#8fe0ff', '#ffd91f', '#efe4c8', '#fee2a2', '#ffffff',
]
# PALETTE-END

BAYER4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
OPAQUE = 192  # ab dieser Deckkraft voll sichtbar, darunter gerastert


# --- Farbabstand in OKLab --------------------------------------------------------------

def _lin(v):
    v /= 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def oklab(rgb):
    r, g, b = (_lin(v) for v in rgb[:3])
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def _dist(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2


_rgb = [pi.hex_color(c)[:3] for c in PALETTE]
_lab = [oklab(c) for c in _rgb]
_cache = {}


def nearest(rgb):
    rgb = tuple(rgb[:3])
    hit = _cache.get(rgb)
    if hit is None:
        lab = oklab(rgb)
        hit = _cache[rgb] = _rgb[min(range(len(_lab)), key=lambda i: _dist(lab, _lab[i]))]
    return hit


# --- Bilder ----------------------------------------------------------------------------

def snap(img, frame_w=None):
    """Zieht jedes Pixel auf die Palette und macht die Transparenz binär (Bayer-Raster). Das Raster läuft
    je Animationsbild (`frame_w`), sonst flackert ein Schatten beim Wechsel der Bilder."""
    if not PALETTE:
        return img
    frame_w = frame_w or img.w
    out = []
    for i, c in enumerate(img.px):
        a = c[3]
        if a == 0:
            out.append((0, 0, 0, 0))
            continue
        if a < OPAQUE:
            x, y = (i % img.w) % frame_w, i // img.w
            if a / OPAQUE * 16 <= BAYER4[(y % 4) * 4 + x % 4] + 0.5:
                out.append((0, 0, 0, 0))
                continue
        out.append(nearest(c) + (255,))
    return pi.Img(img.w, img.h, out)


def downscale_mode(img, w, h):
    """Verkleinert ein großes (KI-)Bild, indem jede Zielzelle die häufigste Palettenfarbe ihres Bereichs
    bekommt statt des Mittelwerts: so entstehen keine neuen Zwischenfarben. Durchsichtig, wenn mehr als
    die Hälfte der Zelle durchsichtig ist."""
    out = pi.Img(w, h)
    for ty in range(h):
        y0, y1 = ty * img.h // h, max(ty * img.h // h + 1, (ty + 1) * img.h // h)
        for tx in range(w):
            x0, x1 = tx * img.w // w, max(tx * img.w // w + 1, (tx + 1) * img.w // w)
            votes = Counter()
            clear = 0
            for y in range(y0, y1):
                row = y * img.w
                for x in range(x0, x1):
                    c = img.px[row + x]
                    if c[3] < 128:
                        clear += 1
                    else:
                        votes[nearest(c) if PALETTE else c[:3]] += 1
            if votes and sum(votes.values()) >= clear:
                out.px[ty * w + tx] = votes.most_common(1)[0][0] + (255,)
    return out


def write_lut(path):
    """Nachschlagetabelle für den Shader: 64 Stufen je Kanal, 512x512 (Rot in x, Grün in y, Blau in 8x8
    Blöcken). Der Shader liest sie mit texelFetch, siehe shaders/art_style.gdshader."""
    lut = pi.Img(512, 512)
    for b in range(64):
        bx, by = (b % 8) * 64, (b // 8) * 64
        for g in range(64):
            for r in range(64):
                c = tuple(round(v * 255 / 63) for v in (r, g, b))
                lut.px[(by + g) * 512 + bx + r] = nearest(c) + (255,)
    pi.write_png(path, lut)


# --- Palette ableiten ------------------------------------------------------------------

def derive(paths, k=SIZE):
    """Gewichtetes k-means in OKLab über die Farben der Screenshots. Gewicht ist die Wurzel der Häufigkeit,
    damit kleine, wichtige Farben (Lebensbalken, Kristalle, Magie) neben dem Boden bestehen."""
    hist = Counter()
    for p in paths:
        img = pi.read_png(p)
        for c in img.px:
            hist[(c[0] >> 2 << 2 | 2, c[1] >> 2 << 2 | 2, c[2] >> 2 << 2 | 2)] += 1
    colors = list(hist)
    labs = [oklab(c) for c in colors]
    weights = [math.sqrt(hist[c]) for c in colors]
    fixed = [oklab(pi.hex_color(a)) for a in ANCHORS]
    rng = random.Random(1)
    centers = list(fixed)
    # k-means++: weit entfernte Farben bevorzugt als Startpunkte
    d2 = [min(_dist(l, c) for c in centers) * w for l, w in zip(labs, weights)]
    while len(centers) < k:
        pick = rng.random() * sum(d2)
        for i, v in enumerate(d2):
            pick -= v
            if pick <= 0:
                break
        centers.append(labs[i])
        d2 = [min(old, _dist(l, labs[i]) * w) for old, l, w in zip(d2, labs, weights)]
    for attempt in range(6):
        for _ in range(20):
            sums = [[0.0, 0.0, 0.0, 0.0] for _ in centers]
            for l, w in zip(labs, weights):
                j = min(range(len(centers)), key=lambda n: _dist(l, centers[n]))
                s = sums[j]
                s[0] += l[0] * w
                s[1] += l[1] * w
                s[2] += l[2] * w
                s[3] += w
            for j in range(len(fixed), len(centers)):
                if sums[j][3]:
                    centers[j] = tuple(v / sums[j][3] for v in sums[j][:3])
        # Zu nahe beieinander liegende Farben: eine davon an die am schlechtesten getroffene Farbe setzen
        crowded = [j for j in range(len(fixed), len(centers))
                   if any(_dist(centers[j], centers[n]) < MIN_GAP ** 2 for n in range(j))]
        if not crowded:
            break
        for j in crowded:
            far = max(range(len(labs)), key=lambda i: min(_dist(labs[i], c) for c in centers) * weights[i])
            centers[j] = labs[far]
    # Jede Palettenfarbe ist die häufigste echte Farbe ihres Clusters (keine erfundenen Mischfarben)
    best = {}
    for c, l, w in zip(colors, labs, weights):
        j = min(range(len(centers)), key=lambda n: _dist(l, centers[n]))
        if j >= len(fixed) and w > best.get(j, (0, None))[0]:
            best[j] = (w, c)
    result = [pi.hex_color(a)[:3] for a in ANCHORS] + [best[j][1] for j in sorted(best)]
    result = sorted(set(result), key=lambda c: oklab(c)[0])
    return ['#%02x%02x%02x' % c for c in result]


def main():
    if len(sys.argv) < 3 or sys.argv[1] != 'derive':
        sys.exit('Aufruf: palette.py derive <screenshots...>')
    colors = derive(sys.argv[2:])
    lines = [f'PALETTE = [']
    for i in range(0, len(colors), 8):
        lines.append('    ' + ', '.join(f"'{c}'" for c in colors[i:i + 8]) + ',')
    lines.append(']')
    path = Path(__file__)
    text = path.read_text()
    text = re.sub(r'(# PALETTE-START.*?\n).*?(# PALETTE-END)', lambda m: m.group(1) + '\n'.join(lines) + '\n'
                  + m.group(2), text, flags=re.S)
    path.write_text(text)
    print(f'{len(colors)} Farben geschrieben.')


if __name__ == '__main__':
    main()
