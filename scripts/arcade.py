# Pixel-art arcade hero for the profile generator (direction A).
# CSS/SMIL animation only -- no JavaScript anywhere. Colours come from
# scripts/tokens.json via s.col(); numbers are computed from the data dict
# passed in at call time, never hardcoded.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from svgkit import Svg, img_b64, text_width, wrap
from cards import TAGS, fit_size, hero_label, name_line_2, sticker_link

_HERE = os.path.dirname(os.path.abspath(__file__))
_AVATAR = os.path.join(_HERE, "icons", "avatar-shiv.jpg")


def _fmt(n):
    return f"{n:,}"


def _score_text(data):
    """Arcade score line from live data: contributions, repos, current streak.
    A part with no real value is left out, never invented."""
    parts = []
    contrib = (data or {}).get("contrib") or {}
    last_year = contrib.get("last_year")
    if last_year is not None:
        parts.append(f"SCORE {_fmt(last_year)}")
    repos = (data or {}).get("repos") or {}
    if repos.get("public_repos") is not None:
        parts.append(f"{_fmt(repos['public_repos'])} REPOS")
    streak = (contrib.get("current_streak") or {}).get("days")
    if streak:
        parts.append(f"STREAK {streak} DAY{'S' if streak != 1 else ''}")
    return "  ·  ".join(parts)


ARCADE_CSS = (
    "@keyframes neon{0%,100%{opacity:1}50%{opacity:.25}}"
    ".neon{animation:neon 1.4s ease-in-out infinite}"
    "@keyframes term-in{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}"
    ".term-line{opacity:0;animation:term-in .45s ease forwards}"
    "@keyframes logo-pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.07)}}"
    ".logo-pulse{animation:logo-pulse 2.4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}"
    "@keyframes blink{50%{opacity:0}}.cur{animation:blink 1.1s steps(1) infinite}"
    "@keyframes flame{0%,100%{opacity:1}50%{opacity:.3}}"
    ".flame-a{animation:flame .7s ease-in-out infinite}"
    ".flame-b{animation:flame .5s ease-in-out infinite}"
    "@media (prefers-reduced-motion:reduce){.neon,.term-line,.logo-pulse,.cur,.flame-a,.flame-b{animation:none}"
    ".term-line{opacity:1}}"
)


def _rocket(s, rx, ry, u=4):
    """Pixel-art rocket drawn from rects (crispEdges), bobbing with SMIL and a
    flickering flame. Grid is 10 wide x 14 tall units of size u."""
    s.add(f'<g style="shape-rendering:crispEdges">'
          f'<animateTransform attributeName="transform" type="translate" '
          f'values="0 0;0 {-2 * u};0 0" dur="2.4s" repeatCount="indefinite"/>')
    def r(gx, gy, gw, gh, fill):
        s.add(f'<rect x="{rx + gx * u}" y="{ry + gy * u}" width="{gw * u}" height="{gh * u}" fill="{s.col(fill)}"/>')
    r(3, 0, 4, 2, "yt")    # nose cone
    r(3, 2, 4, 7, "pop")   # body
    r(4, 4, 2, 2, "yt")    # window
    r(1, 7, 2, 3, "rd")    # left fin
    r(7, 7, 2, 3, "rd")    # right fin
    # flame: outer (go) + inner (yt), flickering at different rates (CSS so the
    # reduced-motion guard can switch it off -- SMIL has no off-switch)
    s.add(f'<rect class="flame-a" x="{rx + 4 * u}" y="{ry + 9 * u}" width="{2 * u}" height="{3 * u}" fill="{s.col("go")}"/>')
    s.add(f'<rect class="flame-b" x="{rx + 4 * u}" y="{ry + 9 * u}" width="{2 * u}" height="{2 * u}" fill="{s.col("yt")}"/>')
    s.add("</g>")


def _terminal_rows(P, size, maxw):
    """Terminal story rows: role + tagline + one now line, each wrapped to maxw.
    Returns a list of run-lists (tspans format) plus the trailing prompt row."""
    rows = [[("$ ", "pop", "m500"), ("whoami", "on-screen", "m500")]]
    role = P.get("role", "")
    if role:
        rows.append([("> ", "go", None), (role, "on-screen-muted", None)])
    tag = P["tagline"]["value"]
    indent = "> "
    iw = text_width(indent, "m400", size)
    for k, part in enumerate(wrap(tag, "m400", size, maxw - iw)):
        prefix = indent if k == 0 else " " * len(indent)
        rows.append([(prefix, "go" if k == 0 else "on-screen-muted", None),
                     (part, "on-screen-muted", None)])
    now = list(P.get("now") or [])
    if now:
        nindent = "> "
        nw = text_width(nindent, "m400", size)
        for k, part in enumerate(wrap(now[0], "m400", size, maxw - nw)):
            prefix = nindent if k == 0 else " " * len(nindent)
            rows.append([(prefix, "go" if k == 0 else "on-screen-muted", None),
                         (part, "on-screen-muted", None)])
    rows.append([("$ ", "pop", "m500")])
    return rows


def _arcade_terminal(s, x, y, w, P, size, lh, pad=18):
    """Small terminal strip (the _terminal look from cards.py) whose lines
    reveal one by one with staggered delays, ending in a blinking cursor."""
    title = f"{P.get('short_name', P['name'].lower())}@arena: ~"
    rows = _terminal_rows(P, size, w - pad * 2)
    h = 38 + 16 + len(rows) * lh + 22
    s.rect(x + 4, y + 4, w, h, "line", 14)
    s.rect(x, y, w, h, "screen", 14, "line", 2)
    s.add(f'<line x1="{x}" y1="{y + 38}" x2="{x + w}" y2="{y + 38}" stroke="{s.col("line")}" stroke-width="2"/>')
    for i, c in enumerate(("pop", "rd", "go")):
        s.add(f'<circle cx="{x + 22 + i * 20}" cy="{y + 19}" r="6" fill="{s.col(c)}" stroke="{s.col("line")}" stroke-width="1.5"/>')
    s.text(x + w / 2, y + 25, title, "m400", 15, "on-screen-muted", "middle")
    ly = y + 38 + 16 + size * 0.7
    for i, line in enumerate(rows):
        s.tspans(x + pad, ly, line, "m400", size,
                 extra=f'class="term-line" style="animation-delay:{0.15 + 0.18 * i:.2f}s"')
        ly += lh
    # blinking cursor on the trailing "$ " prompt row
    cx = x + pad + text_width("$ ", "m500", size)
    s.rect(cx, ly - lh - size * 0.8, size * 0.55, size * 1.05, "on-screen", 1, extra='class="cur"')
    return h


def _stars(s, pts):
    for x, y, fill in pts:
        s.rect(x, y, 4, 4, fill, 1)


def _arcade_desktop(t, data, P):
    W = 880
    # Canvas height is computed from the content, not fixed: a long `now` line
    # wraps the terminal to more rows (a 98-char line needed 50 px more than the
    # old fixed 344 px canvas), and a 3-line tagline must push the chips down
    # instead of overlapping them. Geometry for current data is unchanged
    # (chips at 288, H 344).
    term_rows = _terminal_rows(P, 13, 272 - 36)
    term_h = 38 + 16 + len(term_rows) * 21 + 22
    tag = P["tagline"]["value"]
    tsize = 19
    tag_lines = wrap(tag, "f500", tsize, 520)
    while len(tag_lines) > 2 and tsize > 17:
        tsize -= 1
        tag_lines = wrap(tag, "f500", tsize, 520)
    chips_y = max(288, 240 + 26 * len(tag_lines) + 12)
    # chips wrap to a second row when the row would run into the terminal
    # (left column ends at 560; the terminal starts at x=584)
    places, cx, cy = [], 40, chips_y
    for lab, fill, tcol in TAGS:
        w = text_width(lab, "f600", 15) + 26
        if cx + w > 560:
            cx, cy = 40, cy + 42
        places.append((cx, cy, lab, fill, tcol))
        cx += w + 12
    H = max(344, cy + 32 + 14, 108 + term_h + 13)
    s = Svg(W, H, t, hero_label(P, data))
    s.board()
    s.css.append(ARCADE_CSS)
    # pulsing avatar (the owner's own cartoon avatar, clipped to a circle)
    s.add('<g class="logo-pulse">')
    s.image(32, 26, 64, 64, img_b64(_AVATAR), r=32)
    s.add("</g>")
    # blinking neon PRESS START + live score line (go-ink, not go: light-theme
    # go #2fbf71 on #eef3ff is 2.14:1; go-ink #1d814b passes, dark is unchanged)
    s.text(112, 60, "PRESS START", "m500", 14, "go-ink", cls="neon")
    score = _score_text(data)
    if score:
        s.text(112, 86, score, "m400", 13, "muted")
    _stars(s, [(528, 38, "yt"), (548, 62, "pop"), (566, 34, "go")])
    _rocket(s, 588, 30, u=4)
    # Arena sticker link (top-right)
    stext = P["links"]["arena"]["label"]
    sw = text_width(stext, "f700", 20) + 36
    sticker_link(s, W - sw - 24, 30, sw, 44, 20, stext)
    # name (two lines), tagline, chips -- left column, terminal on the right
    first, second = P["hero_name"]
    size = min(fit_size(first, "f700", 52, 520, 40),
               fit_size(second, "f700", 52, 520, 40))
    name_line_2(s, 40, 142, 206, size, first, second)
    ly = 240
    for line in tag_lines:
        s.text(40, ly, line, "f500", tsize, "muted")
        ly += 26
    for px, py, lab, fill, tcol in places:
        s.chip(px, py, lab, fill, "f600", 15, 32, 13, 2, 9, 3, tcol)
    _arcade_terminal(s, 584, 108, 272, P, 13, 21)
    return s


def _arcade_phone(t, data, P):
    W = 440
    s = Svg(W, 600, t, hero_label(P, data))  # height corrected below
    s.board()
    s.css.append(ARCADE_CSS)
    s.add('<g class="logo-pulse">')
    s.image(24, 22, 56, 56, img_b64(_AVATAR), r=28)
    s.add("</g>")
    s.text(92, 52, "PRESS START", "m500", 14, "go-ink", cls="neon")
    _rocket(s, 204, 26, u=3)
    stext = P["links"]["arena"]["label"]
    sw = text_width(stext, "f700", 17) + 28
    sticker_link(s, W - sw - 14, 22, sw, 34, 17, stext)
    score = _score_text(data)
    if score:
        s.text(24, 102, score, "m400", 14, "muted")
    first, second = P["hero_name"]
    name_line_2(s, 24, 148, 194, 38, first, second)
    tag_lines = wrap(P["tagline"]["value"], "f500", 20, 392)
    ly = 230
    for line in tag_lines:
        s.text(24, ly, line, "f500", 20, "muted")
        ly += 27
    chip_y0 = ly + 12
    places, cx, cy = [], 24, chip_y0
    for lab, fill, tcol in TAGS:
        w = text_width(lab, "f600", 15) + 26
        if cx + w > 416:
            cx, cy = 24, cy + 42
        places.append((cx, cy, lab, fill, tcol))
        cx += w + 12
    for px, py, lab, fill, tcol in places:
        s.chip(px, py, lab, fill, "f600", 15, 32, 13, 2, 9, 3, tcol)
    term_y = cy + 32 + 18
    term_h = _arcade_terminal(s, 14, term_y, 412, P, 15, 24, pad=18)
    s.h = int(term_y + term_h + 18)
    return s


def arcade_label(data, P):
    return hero_label(P, data)


def arcade_assets(data, P):
    return {
        "arcade-dark.svg": _arcade_desktop("dark", data, P),
        "arcade-light.svg": _arcade_desktop("light", data, P),
        "arcade-phone-dark.svg": _arcade_phone("dark", data, P),
        "arcade-phone-light.svg": _arcade_phone("light", data, P),
    }
