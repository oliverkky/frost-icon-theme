#!/usr/bin/env python3
"""Generate Frost's symbolic status icons (src/status/*-symbolic.svg) — DESIGN §8, ADR-005.

Why a generator: families like battery (34 states) and signal bars are parametric; one geometry, every state.
Rules the output obeys (GNOME Shell 50 St recolouring, see RESEARCH.md):
  16×16 canvas · filled shapes only (St ignores strokes) · recolour classes only `success|warning|error`
  · dimmed parts via group opacity .35 (no seams) · draw gaps directly, since Qt SVG ignores clip paths.
One file serves every desktop (ADR-005): GTK/St override `fill` with `!important`, KDE rewrites the
`current-color-scheme` stylesheet that `fill="currentColor"` follows, COSMIC tints the alpha mask.
Run: python3 tools/gen-status.py   (writes src/status/, prints the count)
"""
import math
import os
import re

OUT = os.path.join(os.path.dirname(__file__), "..", "src", "status")
DIM = ".35"
FG = 'fill="currentColor"'
# KDE colour-scheme classes paired with the GTK state classes; KIconLoader replaces this <style> body.
SCHEME = {None: "ColorScheme-Text", "success": "ColorScheme-PositiveText", "warning": "ColorScheme-NeutralText",
          "error": "ColorScheme-NegativeText"}
STYLE = ('<style id="current-color-scheme" type="text/css">.ColorScheme-Text{color:#232629}'
         '.ColorScheme-PositiveText{color:#27ae60}.ColorScheme-NeutralText{color:#f67400}'
         '.ColorScheme-NegativeText{color:#da4453}</style>')


def f(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


# ── geometry helpers (all return path data) ──────────────────────────────────
def rect(x, y, w, h, r=0):
    if not r:
        return f"M{f(x)} {f(y)}h{f(w)}v{f(h)}h{f(-w)}z"
    r = min(r, w / 2, h / 2)
    return (f"M{f(x + r)} {f(y)}h{f(w - 2 * r)}a{f(r)} {f(r)} 0 0 1 {f(r)} {f(r)}v{f(h - 2 * r)}"
            f"a{f(r)} {f(r)} 0 0 1 {f(-r)} {f(r)}h{f(-(w - 2 * r))}a{f(r)} {f(r)} 0 0 1 {f(-r)} {f(-r)}"
            f"v{f(-(h - 2 * r))}a{f(r)} {f(r)} 0 0 1 {f(r)} {f(-r)}z")


def circle(cx, cy, r):
    return f"M{f(cx - r)} {f(cy)}a{f(r)} {f(r)} 0 1 0 {f(2 * r)} 0a{f(r)} {f(r)} 0 1 0 {f(-2 * r)} 0z"


def sector(cx, cy, r0, r1, a0, a1, *, inner_start=None, inner_end=None):
    """Annular sector (r0=0 → wedge). Angles in degrees, 0 = up, clockwise."""
    def pt(r, a):
        t = math.radians(a - 90)
        return cx + r * math.cos(t), cy + r * math.sin(t)
    large = 1 if (a1 - a0) > 180 else 0
    x0, y0 = pt(r1, a0)
    x1, y1 = pt(r1, a1)
    d = f"M{f(x0)} {f(y0)}A{f(r1)} {f(r1)} 0 {large} 1 {f(x1)} {f(y1)}"
    if r0 <= 0:
        return d + f"L{f(cx)} {f(cy)}z"
    x2, y2 = pt(r0, a1 if inner_end is None else inner_end)
    x3, y3 = pt(r0, a0 if inner_start is None else inner_start)
    return d + f"L{f(x2)} {f(y2)}A{f(r0)} {f(r0)} 0 {large} 0 {f(x3)} {f(y3)}z"


def poly(*pts):
    return "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts) + "z"


def thick(points, w=2.0, round_=True):
    """A 'stroke' as filled geometry: one quad per segment (+ round joins/caps). Put in a group for opacity."""
    parts = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        parts.append(poly((x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)))
    if round_:
        parts += [circle(x, y, w / 2) for x, y in points]
    return "".join(parts)


# ── composition ──────────────────────────────────────────────────────────────
def svg(body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">'
            f'{body}</svg>\n')


def g(d, dim=False, cls=None):
    attrs = FG + (f' class="{cls}"' if cls else "")
    inner = f'<path d="{d}" {attrs}/>'
    return f'<g opacity="{DIM}">{inner}</g>' if dim else inner


# The slash is centred on y = x. To leave a 1px gap on both sides, the
# remaining outlines stop at y = x ± 2√2. Bake those edges into the paths:
# Qt ignores clip paths and would otherwise fill the gaps (and badge holes).
SLASH = thick([(2.5, 2.5), (13.5, 13.5)])


def off(d):
    return svg(g(d, dim=True) + g(SLASH))


def slashed_wave(cx, cy, lo, hi, start):
    """Stop a right-facing wave at y = x − 2√2 on both radii."""
    def end(r):
        return 135 - math.degrees(math.asin((2 + (cy - cx) / math.sqrt(2)) / r))
    return sector(cx, cy, lo, hi, start, end(hi), inner_end=end(lo))


# Shared marks — all on whole pixels.
DOTS = rect(3, 13, 2, 2) + rect(7, 13, 2, 2) + rect(11, 13, 2, 2)  # "connecting"


def badge_bang(cls):
    """8-px disc at (12,12) in the state colour, a 2-px '!' knocked out on whole rows (stem 3, gap 1, dot 2)."""
    return f'<path fill-rule="evenodd" class="{cls}" {FG} d="{circle(12, 12, 4)}{rect(11, 9, 2, 3)}{rect(11, 13, 2, 2)}"/>'


def badge_x():
    """Rounded diagonal arms with a full pixel of clearance from the disconnected glyph."""
    return g(thick([(10.5, 10.5), (14.5, 14.5)]) + thick([(10.5, 14.5), (14.5, 10.5)]))


def acquiring(glyph_svg_part):
    """Connecting: a glyph drawn to fit rows 0–11 (whole pixels), dimmed, over the shared dot row 13–15."""
    return svg(f'<g opacity="{DIM}">{glyph_svg_part}</g>' + g(DOTS))


ICONS = {}

# ── Wi-Fi: wedge + 3 bands from apex (8, 14), ±40°, band edges on whole radii ──
WAX, WAY = 8, 14
WIFI = [sector(WAX, WAY, 0, 3, -40, 40), sector(WAX, WAY, 4, 6, -40, 40),
        sector(WAX, WAY, 7, 9, -40, 40), sector(WAX, WAY, 10, 12, -40, 40)]
WIFI_ALL = "".join(WIFI)


def wifi(level):
    lit, dim = "".join(WIFI[:level]), "".join(WIFI[level:])
    return svg((g(lit) if lit else "") + (g(dim, dim=True) if dim else ""))


for i, name in enumerate(["none", "weak", "ok", "good", "excellent"]):
    ICONS[f"network-wireless-signal-{name}-symbolic"] = wifi(i)
ICONS["network-wireless-symbolic"] = wifi(4)
ICONS["network-wireless-connected-symbolic"] = wifi(4)
ICONS["network-wireless-acquiring-symbolic"] = svg(
    f'<g transform="translate(0 -2)"><g opacity="{DIM}"><path d="{WIFI_ALL}" {FG}/></g></g>' + g(DOTS))


def slashed_wifi():
    # The apex meets the slash on its right edge. Each concentric band
    # then crosses the cut at its own angle on the inner and outer arcs.
    def cut(r, side):
        return math.degrees(math.asin((6 / math.sqrt(2) + 2 * side) / r)) - 45
    tip = "M6.072 11.702A3 3 0 0 1 8.177 11.005L9.447 12.275L8 14Z"
    left = "".join(sector(8, 14, lo, hi, -40, cut(hi, -1), inner_end=cut(lo, -1))
                   for lo, hi in [(4, 6), (7, 9), (10, 12)])
    right = "".join(sector(8, 14, lo, hi, cut(hi, 1), 40, inner_start=cut(lo, 1))
                    for lo, hi in [(7, 9), (10, 12)])
    return tip + left + right


ICONS["network-wireless-disabled-symbolic"] = off(slashed_wifi())
# Two full bands leave room for a badge without cutting the signal tip.
WIFI_BADGED = "".join(sector(6, 11, lo, hi, -40, 40) for lo, hi in [(0, 3), (4, 6), (7, 9)])
ICONS["network-wireless-offline-symbolic"] = svg(g(WIFI_BADGED, dim=True) + badge_x())
ICONS["network-wireless-no-route-symbolic"] = svg(g(WIFI_BADGED) + badge_bang("warning"))
ICONS["network-wireless-encrypted-symbolic"] = svg(
    g(WIFI_BADGED) + g(rect(9, 11, 6, 5, 1) + sector(12, 11, 1, 2.5, -90, 90)))
ICONS["network-wireless-hotspot-symbolic"] = svg(g(
    circle(8, 8, 2) + sector(8, 8, 3.5, 5, 225, 315) + sector(8, 8, 3.5, 5, 45, 135) +
    sector(8, 8, 6.5, 8, 235, 305) + sector(8, 8, 6.5, 8, 55, 125)))

# ── Wired: an ethernet port on whole pixels ───────────────────────────────────
# Wired: an RJ45 socket profile — 2-px wall, the clip notch stepped into the outline (never touched by a badge).
RJ45 = "M2 2H14V11H11V13H5V11H2Z" + "M4 4V9H7V11H9V9H12V4Z"
PORT = f'<path fill-rule="evenodd" {FG} d="{RJ45}"/>'
PORT_LOW = f'<g transform="translate(0 -1)">{PORT}</g>'
ICONS["network-wired-symbolic"] = svg(PORT)
ICONS["network-wired-acquiring-symbolic"] = acquiring(PORT_LOW)
PORT_BADGED = "M2 2H14V7H12V4H4V9H7V13H5V11H2Z"
ICONS["network-wired-no-route-symbolic"] = svg(g(PORT_BADGED) + badge_bang("warning"))
ICONS["network-wired-disconnected-symbolic"] = svg(g(PORT_BADGED, dim=True) + badge_x())
ICONS["network-wired-offline-symbolic"] = ICONS["network-wired-disconnected-symbolic"]

# ── VPN: a shield; keyhole is ONE sub-path (circle + slot merged, no evenodd bridge) ─
def keyhole(cx, cy, r, w, bottom):
    h = math.sqrt(r * r - (w / 2) ** 2)
    return (f"M{f(cx - w / 2)} {f(cy + h)}A{f(r)} {f(r)} 0 1 1 {f(cx + w / 2)} {f(cy + h)}"
            f"L{f(cx + w / 2)} {f(bottom)}L{f(cx - w / 2)} {f(bottom)}z")


SHIELD_D = "M8 0L14 2v4q0 4-6 6Q2 10 2 6V2Z" + keyhole(8, 5, 2, 2, 9)
SHIELD = f'<path fill-rule="evenodd" {FG} d="{SHIELD_D}"/>'
CENTER_SHIELD = f'<g transform="translate(0 2)">{SHIELD}</g>'
ICONS["network-vpn-symbolic"] = svg(CENTER_SHIELD)
ICONS["network-vpn-acquiring-symbolic"] = acquiring(SHIELD)
ICONS["network-vpn-disabled-symbolic"] = off(
    "M2 4.828V8Q2 12 8 14L10.25 13.078L8.172 11H7V9.828Z"
    "M5.88 2.586L8 2L14 4V8Q14 9.5 13.087 10.259L9.995 7.167A2 2 0 0 0 7.833 5.005Z")
# Offset the shield to fit a complete keyhole beside the warning disc.
SHIELD_BADGED = "M6 0L12 2V6Q12 6.5 11.9 7A5 5 0 0 0 7.016 11.6L6 12Q0 10 0 6V2Z" + keyhole(6, 5, 2, 2, 9)
ICONS["network-vpn-no-route-symbolic"] = svg(
    f'<path fill-rule="evenodd" {FG} d="{SHIELD_BADGED}"/>' + badge_bang("warning"))

# ── Bluetooth: the rune, 2-px ─────────────────────────────────────────────────
RUNE = thick([(3.5, 4.5), (12, 10.5), (8, 14), (8, 2), (12, 5.5), (3.5, 11.5)], 1.8)
ICONS["bluetooth-active-symbolic"] = svg(g(RUNE))
ICONS["bluetooth-symbolic"] = ICONS["bluetooth-active-symbolic"]
ICONS["bluetooth-disabled-symbolic"] = off(
    "M7.1 4.27V2A.9 .9 0 0 1 8.59 1.323L12.59 4.823Q13.4 5.55 12.52 6.235L10.73 7.90"
    "L9.44 6.61L10.56 5.43L8.9 3.98V6.07Z"
    "M5.92 8.748L2.98 10.765A.9 .9 0 0 0 4.02 12.235L7.1 10.06V14"
    "A.9 .9 0 0 0 8.59 14.677L10.42 13.25L9.13 11.96L8.9 12.02V11.73Z")
RUNE_LOW = thick([(3.5, 3.5), (12, 8.5), (8, 11), (8, 1), (12, 3.5), (3.5, 8.5)], 1.6)
ICONS["bluetooth-acquiring-symbolic"] = acquiring(g(RUNE_LOW))

# ── Volume: keep the speaker fixed when the level changes. The wave crests
#    land on whole columns with one clear column between neighbouring waves.
SPEAKER = "M0 6Q0 5 1 5H2L5 2.4Q6 1.6 6 3V13Q6 14.4 5 13.6L2 11H1Q0 11 0 10Z"
WAVES = [
    "M7 5Q9 5.5 9 8T7 11Z",
    sector(5, 8, 5, 7, 48, 132),
    sector(5, 8, 8, 10, 48, 132),
]


def volume(level):
    return svg(g(SPEAKER + "".join(WAVES[:level])))


# End the outer waves at y = 7, one row above the badge.
def upper_wave(lo, hi):
    def end(r):
        return math.degrees(math.acos(1 / r))
    return sector(5, 8, lo, hi, 48, end(hi), inner_end=end(lo))


ICONS["audio-volume-low-symbolic"] = volume(1)
ICONS["audio-volume-medium-symbolic"] = volume(2)
ICONS["audio-volume-high-symbolic"] = volume(3)
ICONS["audio-volume-overamplified-symbolic"] = svg(
    g(SPEAKER + "M7 5Q9 5.5 9 8A5 5 0 0 0 7 11Z" + upper_wave(5, 7) + upper_wave(8, 10)) + badge_bang("warning"))
ICONS["audio-volume-muted-symbolic"] = off(
    "M0 6Q0 5 1 5H2.172L6 8.828V13Q6 14.4 5 13.6L2 11H1Q0 11 0 10Z"
    + slashed_wave(5, 8, 5, 7, 48) + slashed_wave(5, 8, 8, 10, 48))

# ── Microphone (owner decision 2026-09-19): the Shell shows this indicator ONLY while an app is recording, so the
#    whole icon is drawn in the in-use colour (`warning` = orange, GNOME's privacy colour) — clear under Dash to
#    Panel too, whose panel does not get Yaru's `.privacy-indicator` CSS colour. Shape: a solid mic + two sound arcs
#    (as Yaru), the input level lit arc by arc (low: both dim, medium: one, high: both). Muted = neutral + slash.
MIC = rect(3, 1, 4, 8, 2) + sector(5, 7, 3.25, 5, 90, 270) + rect(4, 11, 2, 4) + rect(2, 14, 6, 2, 1)
MIC_ARCS = [sector(5, 6, 6.25, 8, 55, 125), sector(5, 6, 9.25, 11, 58, 122)]


def mic(level, live=True):
    lit, dim = "".join(MIC_ARCS[:level]), "".join(MIC_ARCS[level:])
    cls = "warning" if live else None
    return svg(g(MIC, cls=cls) + (g(lit, cls=cls) if lit else "") + (g(dim, dim=True, cls=cls) if dim else ""))


ICONS["microphone-sensitivity-low-symbolic"] = mic(0)
ICONS["microphone-sensitivity-medium-symbolic"] = mic(1)
ICONS["microphone-sensitivity-high-symbolic"] = mic(2)
ICONS["microphone-sensitivity-muted-symbolic"] = off(
    "M3 5.828V7A2 2 0 0 0 5.938 8.766Z M3.99 1.162A2 2 0 0 1 7 3V4.172Z"
    + sector(5, 7, 3.25, 5, 141.73, 270, inner_start=145.38) + rect(4, 11, 2, 4) + rect(2, 14, 6, 2, 1)
    + slashed_wave(5, 6, 6.25, 8, 55) + slashed_wave(5, 6, 9.25, 11, 58))
ICONS["audio-input-microphone-symbolic"] = mic(2, live=False)  # device icon (Settings, lists): not "in use"

# ── Battery: 1-px frame, flat terminal join and a 9-column fill track.
FILL_X, FILL_Y, FILL_W, FILL_H = 2, 5, 9, 6
# Draw the terminal and outer frame as one outline to avoid a hairline
# seam. End the frame early for each badge, leaving the level untouched.
FRAME_TOP = "M0 5A2 2 0 0 1 2 3H11A2 2 0 0 1 13 5V6H14Q15 6 15 7"
B_FRAME = FRAME_TOP + "V9Q15 10 14 10H13V11A2 2 0 0 1 11 13H2A2 2 0 0 1 0 11Z" + rect(1, 4, 11, 8, 1)
FRAME_BOTTOM = "V5A1 1 0 0 0 11 4H2A1 1 0 0 0 1 5V11A1 1 0 0 0 2 12"
BADGES = {
    "charging": ("M15.8 9L10 13.5H12.5L11.2 16L16 11.5H14.5Z", "V8H14L12 10", 9, "success"),
    "plugged-in": ("M12 10H13V12H15V10H16V13Q16 14.5 14.5 14.5V16H13.5V14.5Q12 14.5 12 13Z",
                   "V9H12", 11, None),
    "charged": (thick([(9.5, 13), (11.5, 15), (15, 11.5)], 1.8), "V9H14L12 11", 8, "success"),
}
BANG = rect(5.5, 5, 2, 3) + rect(5.5, 9, 2, 2)  # centred in the 11-px interior


def battery(level, state=""):
    """level 0..100 (step 10); state '' | 'charging' | 'plugged-in' | 'charged'."""
    critical = level <= 10 and not state
    klass = lambda c: f' class="{c}"' if c else ""
    # 10% and 20% need visibly different fills while connected to power.
    w = .5 if level == 10 else max(0, min(FILL_W, level // 10 - 1))
    if state in BADGES:
        mark, cap, end, mark_cls = BADGES[state]
        frame = FRAME_TOP + cap + FRAME_BOTTOM + f"H{end}V13H2A2 2 0 0 1 0 11Z"
        body = [g(frame), g(mark, cls=mark_cls)]
    else:
        body = [f'<path fill-rule="evenodd" {FG} d="{B_FRAME}"/>']
    if critical:
        body.append(f'<path class="error" {FG} d="{BANG}"/>')
    elif w:
        cls = "warning" if level == 20 and not state else ("success" if state == "charged" else None)
        body.append(f'<path {FG}{klass(cls)} d="{rect(FILL_X, FILL_Y, w, FILL_H)}"/>')
    return svg("".join(body))


for lv in range(0, 101, 10):
    ICONS[f"battery-level-{lv}-symbolic"] = battery(lv)
    ICONS[f"battery-level-{lv}-charging-symbolic"] = battery(lv, "charging")
    ICONS[f"battery-level-{lv}-plugged-in-symbolic"] = battery(lv, "plugged-in")
ICONS["battery-level-100-charged-symbolic"] = battery(100, "charged")
ICONS["battery-missing-symbolic"] = svg(
    f'<g opacity="{DIM}"><path fill-rule="evenodd" {FG} d="{B_FRAME}"/></g><path {FG} d="{BANG}"/>')  # whole-row '!'

# ── Privacy / activity indicators — one colour (the Shell paints them itself) ──
ICONS["camera-web-symbolic"] = svg(
    f'<path fill-rule="evenodd" {FG} d="{circle(8, 6.5, 5.5)}{circle(8, 6.5, 2.5)}"/>' + g(rect(5, 13, 6, 2, 1) + rect(7, 11.5, 2, 2)))
ICONS["location-services-active-symbolic"] = svg(
    f'<path fill-rule="evenodd" {FG} d="M8 1C5.2 1 3 3.2 3 6c0 3.6 5 9 5 9s5-5.4 5-9c0-2.8-2.2-5-5-5z{circle(8, 6, 2)}"/>')
ICONS["media-record-symbolic"] = svg(g(circle(8, 8, 5)))
ICONS["screen-shared-symbolic"] = svg(
    f'<path fill-rule="evenodd" {FG} d="{rect(1, 2, 14, 10, 2)}{rect(2.5, 3.5, 11, 7, 1)}"/>' + g(rect(5, 13, 6, 2, 1)) +
    g(poly((8, 4.5), (11, 7.5), (9, 7.5), (9, 9.5), (7, 9.5), (7, 7.5), (5, 7.5))))

# ── Quick-settings / indicators ───────────────────────────────────────────────
RAYS = "".join(rect(x, y, 2, 2, 0.4) for x, y in [(1, 7), (13, 7), (7, 1), (7, 13), (3, 3), (11, 3), (3, 11), (11, 11)])
ICONS["display-brightness-symbolic"] = svg(g(circle(8, 8, 3) + RAYS))
def crescent(c1, r1, c2, r2):
    """One closed path: the part of circle 1 outside circle 2 (no clip, no evenodd ghost ring)."""
    (x1, y1), (x2, y2) = c1, c2
    d = math.hypot(x2 - x1, y2 - y1)
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d); h = math.sqrt(r1 * r1 - a * a)
    mx, my = x1 + a * (x2 - x1) / d, y1 + a * (y2 - y1) / d
    p1 = (mx + h * (y2 - y1) / d, my - h * (x2 - x1) / d); p2 = (mx - h * (y2 - y1) / d, my + h * (x2 - x1) / d)
    return (f"M{f(p1[0])} {f(p1[1])}A{f(r1)} {f(r1)} 0 1 0 {f(p2[0])} {f(p2[1])}"
            f"A{f(r2)} {f(r2)} 0 0 1 {f(p1[0])} {f(p1[1])}z")
ICONS["night-light-symbolic"] = svg(g(crescent((8, 8.5), 6.5, (12, 4.5), 5.2)))
PLANE = ("M7.1 1.6c0-.9 1.8-.9 1.8 0v4.3l5.6 3.3v1.7l-5.6-1.6v3.1l1.7 1.3v1.3L8 14.2l-2.6.8v-1.3l1.7-1.3V9.3"
         "l-5.6 1.6V9.2l5.6-3.3z")
ICONS["airplane-mode-symbolic"] = svg(g(PLANE))
ICONS["airplane-mode-disabled-symbolic"] = off(
    "M7.1 4.27V1.6c0-.9 1.8-.9 1.8 0v4.3l5.6 3.3v1.7L13.49 10.62Z"
    "M1.5 9.2L4.568 7.396L6.638 9.466L1.5 10.9Z"
    "M7.1 9.93L8.9 11.73V12.4L10.6 13.7V15L8 14.2L5.4 15V13.7L7.1 12.4Z")
BELL = ("M8 1C5.3 1 3.5 3 3.5 6V9L2 11Q1.5 12 3 12H13Q14.5 12 14 11L12.5 9V6C12.5 3 10.7 1 8 1Z" + rect(6, 13, 4, 2, 1))
ICONS["notifications-symbolic"] = svg(g(BELL))
ICONS["notifications-disabled-symbolic"] = off(
    "M3.5 6.328V9L2 11Q1.5 12 3 12H9.172Z" + rect(6, 13, 4, 2, 1) +
    "M5.03 2.20Q6.1 1 8 1C10.7 1 12.5 3 12.5 6V9.672Z")
GAUGE = sector(8, 10, 5, 7, -100, 100)
ICONS["power-profile-balanced-symbolic"] = svg(g(GAUGE) + g(thick([(8, 10), (8, 6.8)], 1.8)) + g(circle(8, 10, 1.6)))
ICONS["power-profile-performance-symbolic"] = svg(
    g(GAUGE) + g(thick([(8, 10), (10.3, 7.7)], 1.8)) + g(circle(8, 10, 1.6)))
ICONS["power-profile-power-saver-symbolic"] = svg(g(
    "M13.5 2.5C7 2.5 2.5 5.6 2.5 10.2c0 1.2.3 2.2.9 3.1L2.2 14.5l1 1 1.3-1.3c.8.5 1.8.8 2.9.8 4.7 0 6.1-4.6 6.1-12.5z"
    "M5.2 12.3l5.5-5.5.8.8-5.5 5.5z"))


def color_scheme(doc):
    """Give every painted path its KDE colour-scheme class (next to any GTK state class) and add the stylesheet."""
    def tag(m):
        cls = re.search(r' class="(\w+)"', m.group(0))
        state = cls.group(1) if cls else None
        t = m.group(0).replace(cls.group(0), "") if cls else m.group(0)
        return t.replace("<path", f'<path class="{(state + " ") if state else ""}{SCHEME[state]}"', 1)
    doc = re.sub(r"<path[^>]*" + re.escape(FG) + r"[^>]*>", tag, doc)
    return doc.replace('viewBox="0 0 16 16">', 'viewBox="0 0 16 16">' + STYLE, 1)


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, body in ICONS.items():
        with open(os.path.join(OUT, f"{name}.svg"), "w") as fh:
            fh.write(color_scheme(body))
    print(f"gen-status: {len(ICONS)} symbolic icons → src/status/")


if __name__ == "__main__":
    main()
