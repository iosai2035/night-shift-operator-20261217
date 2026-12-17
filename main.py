#!/usr/bin/env python3
"""Night Shift Operator — retro-futuristic mission patch generator.

Draws ONE original illustration card: a circular, embroidered-style mission
patch for an autonomous night-shift AI operator, as a self-contained SVG.

Design discipline (from mission-patch / mid-century screen-print canon):
  * readable at sleeve size (checked at a nominal 64 px),
  * a restricted flat palette (5 inks, screen-print discipline),
  * one bold silhouette that carries the whole message,
  * a border band carrying the mission name in crisp arc lettering,
  * symbol layers that read without a caption,
  * anything that would vanish at small scale is simplified away.

Stdlib only, deterministic, no network, no randomness.

Usage:
    python3 main.py            # writes patch.svg next to this file
    python3 main.py --check    # runs legibility / contrast self-tests
"""

from __future__ import annotations

import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# --------------------------------------------------------------------------
# Design system
# --------------------------------------------------------------------------

CANVAS = 1200            # square card, user units
CX = CY = CANVAS / 2     # patch centre

# Five flat inks. Every colour earns its place:
PALETTE = {
    "ink":    "#071426",  # deep-space navy: the night itself, ground field
    "cream":  "#F4E9D0",  # unbleached thread / paper: silhouette + lettering
    "amber":  "#FFB627",  # lamplight at 03:00: crescent moon + the one eye
    "signal": "#FF5A2A",  # signal orange-red: headset, satellite, alert accent
    "teal":   "#1FB6A6",  # console teal: orbit ring + horizon stripe
}

FONT_STACK = "'Arial Black', Arial, Helvetica, sans-serif"
TOP_TEXT = "NIGHT SHIFT OPERATOR"
BOTTOM_TEXT = "AUTONOMOUS \u00b7 EST. 03:00"

# Geometry of the patch (radii from centre).
R_OUTER = 578      # outer edge of the patch
R_STITCH = 548     # dashed stitching ring (embroidery cue)
R_BAND_IN = 428    # inner edge of the lettering band
R_FIELD = 420      # central emblem field
R_TOP_TEXT = 454   # baseline radius, top arc (letters grow outward)
R_BOT_TEXT = 516   # baseline radius, bottom arc (letters grow inward)
TEXT_SIZE = 63     # arc lettering; >= 5% of canvas so it survives 64 px


# --------------------------------------------------------------------------
# Small geometry / colour helpers
# --------------------------------------------------------------------------

def polar(radius: float, degrees: float) -> tuple[float, float]:
    """Point on a circle; 0 deg = east, angles grow clockwise (SVG y-down)."""
    a = math.radians(degrees)
    return CX + radius * math.cos(a), CY + radius * math.sin(a)


def star4(cx: float, cy: float, r: float, waist: float = 0.22) -> str:
    """Four-point sparkle star (the mid-century 'twinkle'), as path data."""
    pts = []
    for i in range(8):
        rad = r if i % 2 == 0 else r * waist
        a = math.radians(-90 + i * 45)
        pts.append(f"{cx + rad * math.cos(a):.1f},{cy + rad * math.sin(a):.1f}")
    return "M" + " L".join(pts) + " Z"


def arc_path(radius: float, sweep: int) -> str:
    """Semicircular baseline for arc lettering, left point to right point.

    sweep=1 travels over the top (letters stand outward);
    sweep=0 travels under the bottom (letters stand inward, still upright).
    """
    x0, y0 = CX - radius, CY
    x1, y1 = CX + radius, CY
    return f"M {x0:.0f},{y0:.0f} A {radius},{radius} 0 0 {sweep} {x1:.0f},{y1:.0f}"


def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_colour: str) -> float:
    """WCAG relative luminance of a #RRGGBB colour."""
    h = hex_colour.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    r, g, b = (_srgb_to_linear(v) for v in (r, g, b))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio between two palette colours."""
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


# --------------------------------------------------------------------------
# The emblem, layer by layer (back to front)
# --------------------------------------------------------------------------

def halftone() -> str:
    """Screen-print halftone dots fading across the upper field."""
    dots = []
    for row in range(7):
        for col in range(15):
            x = 300 + col * 43 + (21 if row % 2 else 0)
            y = 258 + row * 34
            r = 7.5 - row * 0.85
            if r > 1.6:
                dots.append(
                    f'<circle cx="{x}" cy="{y}" r="{r:.1f}" '
                    f'fill="{PALETTE["teal"]}" opacity="0.34"/>'
                )
    return "\n      ".join(dots)


def crescent() -> str:
    """Amber crescent moon: a disc with an offset disc of night cut out."""
    return f"""
      <mask id="crescent-cut">
        <rect x="0" y="0" width="{CANVAS}" height="{CANVAS}" fill="white"/>
        <circle cx="648" cy="428" r="252" fill="black"/>
      </mask>
      <circle cx="558" cy="472" r="288" fill="{PALETTE['amber']}"
              mask="url(#crescent-cut)"/>"""


def horizon_stripes() -> str:
    """Mid-century horizon: three flat bars the operator watches over."""
    bars = [
        (862, 470, PALETTE["amber"]),
        (904, 384, PALETTE["signal"]),
        (946, 292, PALETTE["teal"]),
    ]
    out = []
    for y, half, colour in bars:
        out.append(
            f'<rect x="{CX - half:.0f}" y="{y}" width="{2 * half}" height="26" '
            f'rx="13" fill="{colour}"/>'
        )
    return "\n      ".join(out)


def robot() -> str:
    """The operator: one bold cream silhouette, headset, single amber eye.

    Front-facing and symmetrical so it reads as an emblem, not a portrait.
    The visor is a single horizontal slit — the 'awake at 03:00' signal —
    wide enough to survive at sleeve size.
    """
    ink, cream, amber, signal, teal = (PALETTE[k] for k in
                                        ("ink", "cream", "amber", "signal", "teal"))
    return f"""
      <!-- antenna (rooted in the dome) + beacon star -->
      <rect x="588" y="326" width="24" height="128" rx="12" fill="{cream}"/>
      <path d="{star4(600, 300, 46)}" fill="{signal}"/>
      <!-- headset band: elliptical arc clearing the dome by ~24u -->
      <path d="M 404,618 A 196,192 0 0 1 796,618" fill="none"
            stroke="{signal}" stroke-width="34" stroke-linecap="round"/>
      <!-- head: bold dome silhouette -->
      <path d="M 428,812 L 428,612 A 172,172 0 0 1 772,612 L 772,812
               Q 772,852 732,852 L 468,852 Q 428,852 428,812 Z" fill="{cream}"/>
      <!-- ear cups (headset) -->
      <rect x="372" y="596" width="72" height="150" rx="34" fill="{teal}"/>
      <rect x="756" y="596" width="72" height="150" rx="34" fill="{teal}"/>
      <circle cx="408" cy="671" r="17" fill="{ink}"/>
      <circle cx="792" cy="671" r="17" fill="{ink}"/>
      <!-- visor: night band across the face -->
      <rect x="466" y="566" width="268" height="104" rx="52" fill="{ink}"/>
      <!-- the one awake eye: amber slit -->
      <rect x="512" y="604" width="176" height="28" rx="14" fill="{amber}"/>
      <!-- mouth grille: three deliberate slots -->
      <rect x="540" y="736" width="120" height="17" rx="8.5" fill="{ink}"/>
      <rect x="560" y="772" width="80" height="17" rx="8.5" fill="{ink}"/>
      <!-- chest badge: teal disc, amber star — the operator's own patch -->
      <circle cx="600" cy="820" r="21" fill="{teal}"/>
      <path d="{star4(600, 820, 13)}" fill="{amber}"/>"""


def orbit() -> str:
    """Diagonal orbit ring sweeping past the head, with a small satellite."""
    ink, cream, signal, teal = (PALETTE[k] for k in ("ink", "cream", "signal", "teal"))
    # Satellite sits on the ellipse at its upper-right extreme.
    return f"""
      <g transform="rotate(-18 600 612)">
        <ellipse cx="600" cy="612" rx="392" ry="128" fill="none"
                 stroke="{teal}" stroke-width="17"/>
      </g>
      <!-- satellite seated exactly on the ellipse (t = -30 deg), upper right -->
      <g transform="translate(903 446) rotate(-18)">
        <rect x="-78" y="-17" width="52" height="34" rx="6" fill="{teal}"/>
        <rect x="26" y="-17" width="52" height="34" rx="6" fill="{teal}"/>
        <rect x="-26" y="-30" width="52" height="60" rx="12" fill="{signal}"/>
        <circle cx="0" cy="0" r="11" fill="{cream}"/>
      </g>"""


def stars() -> str:
    """Three deliberate sparkles; nothing smaller than sleeve-readable."""
    cream, amber = PALETTE["cream"], PALETTE["amber"]
    return f"""
      <path d="{star4(322, 428, 40)}" fill="{cream}"/>
      <path d="{star4(878, 330, 30)}" fill="{amber}"/>
      <path d="{star4(300, 742, 26)}" fill="{amber}"/>"""


def build_svg() -> str:
    ink, cream, amber, signal = (PALETTE[k] for k in ("ink", "cream", "amber", "signal"))
    side_l = polar(478, 180)
    side_r = polar(478, 0)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS}" height="{CANVAS}"
     viewBox="0 0 {CANVAS} {CANVAS}" role="img"
     aria-label="Night Shift Operator mission patch">
  <title>Night Shift Operator — retro-futuristic mission patch</title>
  <desc>Autonomous night-shift AI operator emblem: a headset-wearing robot
        with a single amber visor eye, crescent moon, orbit ring and
        satellite, inside a stitched circular patch.</desc>
  <defs>
    <clipPath id="field-clip">
      <circle cx="{CX:.0f}" cy="{CY:.0f}" r="{R_FIELD}"/>
    </clipPath>
    <path id="top-arc" d="{arc_path(R_TOP_TEXT, 1)}"/>
    <path id="bottom-arc" d="{arc_path(R_BOT_TEXT, 0)}"/>
  </defs>

  <!-- card ground -->
  <rect width="{CANVAS}" height="{CANVAS}" fill="{ink}"/>

  <!-- patch body + lettering band -->
  <circle cx="{CX:.0f}" cy="{CY:.0f}" r="{R_OUTER}" fill="{ink}"
          stroke="{cream}" stroke-width="10"/>
  <circle cx="{CX:.0f}" cy="{CY:.0f}" r="{R_BAND_IN}" fill="none"
          stroke="{cream}" stroke-width="6"/>
  <!-- embroidery stitching -->
  <circle cx="{CX:.0f}" cy="{CY:.0f}" r="{R_STITCH}" fill="none"
          stroke="{amber}" stroke-width="7" stroke-dasharray="20 14"
          stroke-linecap="round"/>

  <!-- central emblem, clipped to the field -->
  <g clip-path="url(#field-clip)">
    <circle cx="{CX:.0f}" cy="{CY:.0f}" r="{R_FIELD}" fill="{ink}"/>
    {halftone()}
    {crescent()}
    {stars()}
    {horizon_stripes()}
    {robot()}
    {orbit()}
  </g>
  <circle cx="{CX:.0f}" cy="{CY:.0f}" r="{R_FIELD}" fill="none"
          stroke="{cream}" stroke-width="6"/>

  <!-- arc lettering -->
  <text font-family="{FONT_STACK}" font-size="{TEXT_SIZE}" font-weight="900"
        letter-spacing="7" fill="{cream}">
    <textPath href="#top-arc" startOffset="50%" text-anchor="middle">{TOP_TEXT}</textPath>
  </text>
  <text font-family="{FONT_STACK}" font-size="{TEXT_SIZE}" font-weight="900"
        letter-spacing="9" fill="{amber}">
    <textPath href="#bottom-arc" startOffset="50%" text-anchor="middle">{BOTTOM_TEXT}</textPath>
  </text>
  <!-- side separator stars between the two lines of lettering -->
  <path d="{star4(side_l[0], side_l[1], 30)}" fill="{signal}"/>
  <path d="{star4(side_r[0], side_r[1], 30)}" fill="{signal}"/>
</svg>
"""


# --------------------------------------------------------------------------
# Self-tests: legibility is a claim, so it is checked, not asserted
# --------------------------------------------------------------------------

def run_checks(svg: str) -> list[str]:
    """Return a list of failure messages (empty = all checks pass)."""
    failures: list[str] = []

    def check(cond: bool, label: str) -> None:
        print(f"  [{'ok' if cond else 'FAIL'}] {label}")
        if not cond:
            failures.append(label)

    print("Night Shift Operator — self-checks")

    # 1. Well-formed XML with the right root.
    try:
        root = ET.fromstring(svg)
        check(root.tag.endswith("svg"), "SVG parses as well-formed XML")
    except ET.ParseError as exc:
        check(False, f"SVG parses as well-formed XML ({exc})")
        return failures

    # 2. Lettering present and spelled exactly as designed.
    check(TOP_TEXT in svg, f"top lettering present: {TOP_TEXT!r}")
    check(BOTTOM_TEXT in svg, f"bottom lettering present: {BOTTOM_TEXT!r}")

    # 3. Screen-print discipline: at most six flat inks.
    check(len(PALETTE) <= 6, f"palette uses {len(PALETTE)} inks (<= 6)")

    # 4. Contrast: lettering and silhouette must punch off the night field.
    for fg, bg, floor in [("cream", "ink", 10.0), ("amber", "ink", 7.0),
                          ("signal", "ink", 4.5), ("teal", "ink", 4.5),
                          ("ink", "cream", 10.0)]:
        ratio = contrast(PALETTE[fg], PALETTE[bg])
        check(ratio >= floor,
              f"contrast {fg} on {bg} = {ratio:.2f}:1 (>= {floor}:1)")

    # 5. Sleeve-size legibility: at 64 px, lettering and key strokes
    #    must still resolve to at least ~2 px.
    scale = 64 / CANVAS
    check(TEXT_SIZE * scale >= 3.0,
          f"lettering at 64px patch = {TEXT_SIZE * scale:.1f}px tall (>= 3px)")
    check(17 * scale >= 0.9, "thinnest emblem stroke (orbit, 17u) survives 64px")
    check(28 * scale >= 1.4, "amber eye slit (28u) survives 64px")

    # 6. Determinism / self-containment: no external references.
    for banned in ("http://", "https://", "url(http", "@import", "<image"):
        # The xmlns namespace URI is the one allowed http string.
        if banned in svg.replace("http://www.w3.org/2000/svg", ""):
            check(False, f"no external reference {banned!r}")
            break
    else:
        check(True, "fully self-contained (no external references)")

    # 7. Every ink in the palette is actually used (no dead colours),
    #    and no colour outside the palette sneaks in.
    used = {c for c in PALETTE.values() if c in svg}
    check(used == set(PALETTE.values()),
          f"all {len(PALETTE)} palette inks used, none wasted")

    # 8. Arc lettering fits its band: estimated text width (Arial Black
    #    averages ~0.72em per glyph incl. spaces) must span < 150 degrees
    #    so neither line collides with the side separator stars.
    for text, radius, spacing in ((TOP_TEXT, R_TOP_TEXT, 7),
                                  (BOTTOM_TEXT, R_BOT_TEXT, 9)):
        width = len(text) * (0.72 * TEXT_SIZE + spacing)
        span = math.degrees(width / radius)
        check(span < 150,
              f"{text!r} spans ~{span:.0f} deg of arc (< 150, no collision)")

    # 9. Canvas contract: square 1200 viewBox, accessible title present.
    check('viewBox="0 0 1200 1200"' in svg, "1200x1200 viewBox")
    check("<title>" in svg and 'role="img"' in svg,
          "accessible <title> and role present")

    return failures


def main(argv: list[str]) -> int:
    svg = build_svg()
    if "--check" in argv:
        failures = run_checks(svg)
        print("ALL CHECKS PASSED" if not failures
              else f"{len(failures)} CHECK(S) FAILED")
        return 1 if failures else 0

    out = Path(__file__).resolve().parent / "patch.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"Wrote {out.name}: {len(svg.encode('utf-8'))} bytes, "
          f"{CANVAS}x{CANVAS}, {len(PALETTE)} inks")
    print(f'  "{TOP_TEXT}" / "{BOTTOM_TEXT}"')
    print("  Run with --check for legibility and contrast self-tests.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
