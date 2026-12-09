# Mission control dashboard: four animated gauges (contributions, streak, repos, stars) plus a
# "currently building" status panel. Desktop is 880 wide, phone 440 wide, each in dark and light.
# Every number comes from the data dict at call time (the nightly rebuild re-fetches live data) —
# nothing is hardcoded. Colours come from scripts/tokens.json via s.col(), never as hex.
# Animation is SMIL (fill-width <animate>, which runs in an <img>-embedded SVG) plus CSS for the
# pulsing live dot and the flickering streak flame; a prefers-reduced-motion guard disables the
# CSS animations. No JavaScript anywhere.
from board import icon
from cards import PULSE_CSS, challenge_view, fit_size, fmt, long_date
from svgkit import Svg, text_width, wrap

GAUGE_FILLS = ("pop", "go", "pop", "go")


def _nice_max(v):
    """The next round number above v, from the 10/25/50/100/250/500/1000/2500 ladder, so the gauge
    scale is transparent (e.g. 2023 -> 2500, 22 -> 25, 4 -> 10)."""
    for m in (10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000, 250000):
        if m > v:
            return m
    return int(v * 1.25 // 1000 * 1000 + 1000)


def mission_label(data, P):
    c, r = data["contrib"], data["repos"]
    cur = c["current_streak"]["days"]
    return (f"Mission control: {fmt(c['last_year'])} contributions in the last year, "
            f"{cur}-day streak, {r['public_repos']} repos, {r['stars']} stars")


def _gauges(data):
    """(label, big number, value, scale max, caption, icon kind, flicker?) — all from live data."""
    c, r = data["contrib"], data["repos"]
    cur, best = c["current_streak"]["days"], c["longest_streak"]["days"]
    return [
        ("CONTRIBUTIONS", fmt(c["last_year"]), c["last_year"], _nice_max(c["last_year"]),
         "in the last year", "calendar", False),
        ("CURRENT STREAK", f"{cur} day{'s' if cur != 1 else ''}", cur, best if best > 0 else 10,
         f"longest: {best} day{'s' if best != 1 else ''}", "flame", True),
        ("PUBLIC REPOS", fmt(r["public_repos"]), r["public_repos"], _nice_max(r["public_repos"]),
         "on GitHub", "folder", False),
        ("STARS", fmt(r["stars"]), r["stars"], _nice_max(r["stars"]),
         "earned", "star", False),
    ]


def _gauge(s, x, y, w, h, g, fill, phone=False):
    """One gauge card. The fill rect animates its width from 0 to its proportion once on load
    (SMIL, fill="freeze"); the scale is printed so the proportion is transparent."""
    label, number, value, vmax, caption, kind, flick = g
    ratio = min(value / vmax, 1.0) if vmax else 0.0
    s.card(x, y, w, h)
    lsize = 15 if phone else 13
    s.text(x + 16, y + 30, label, "m500", lsize, "muted")
    # icon size first: the big number must stop short of the flame -- a wide
    # number ("16 days") at ratio 1 used to touch the flame ink
    isize = (30 if phone else 28) + (int(20 * ratio) if flick else 0)
    nsize = fit_size(number, "f700", 36 if phone else 40, w - 32 - isize - 8, 24)
    s.text(x + 16, y + 76, number, "f700", nsize)
    # icon top right: the flame flickers, its size growing with the streak ratio
    ix, iy = x + w - 16 - isize, y + 12
    if flick:
        dur = 1.8 - 0.8 * ratio
        s.css.append(f"@keyframes flick{{0%,100%{{opacity:1}}50%{{opacity:.45}}}}"
                     f".flick{{animation:flick {dur:.2f}s ease-in-out infinite}}"
                     "@media (prefers-reduced-motion:reduce){.flick{animation:none}}")
        s.add('<g class="flick">')
        icon(s, kind, ix, iy, isize, "pop")
        s.add("</g>")
    else:
        icon(s, kind, ix, iy, isize, "pop")
    # bar: groove track, then the animated fill
    bar_y, bar_h = (y + 88, 14) if phone else (y + 90, 16)
    s.rect(x + 16, bar_y, w - 32, bar_h, "bg", 99, "line", 1.5)
    inner = w - 32 - 3
    fw = inner * ratio
    if value > 0:
        fw = max(fw, 3)
    s.add(f'<rect x="{x + 17.5:.1f}" y="{bar_y + 1.5:.1f}" width="0" height="{bar_h - 3:.1f}" '
          f'rx="{(bar_h - 3) / 2:.1f}" fill="{s.col(fill)}">'
          f'<animate attributeName="width" from="0" to="{fw:.1f}" dur="1.2s" fill="freeze"/></rect>')
    scale = f"0 \u2014 {fmt(vmax)}"
    ssize = 14 if phone else 13
    csize = fit_size(caption, "m400", ssize, w - 32 - text_width(scale, "m400", ssize) - 12, 14) if phone \
        else fit_size(caption, "m400", ssize, w - 32, 12)
    if phone:
        # one line: scale left, caption right
        s.text(x + 16, y + 122, scale, "m400", ssize, "muted")
        s.text(x + w - 16, y + 122, caption, "m400", csize, "muted", "end")
    else:
        s.text(x + 16, y + 128, scale, "m400", ssize, "muted")
        s.text(x + 16, y + 150, caption, "m400", csize, "muted")
    return h


def _status_lines(data, P):
    """The 'currently building' lines: the live challenge first (only when active), then P['now']."""
    lines = []
    v = challenge_view(data.get("challenge"))
    if v and v["live"]:
        lines.append(f"{v['now'][0]}: {v['now'][1]}")
    lines += list(P.get("now", []))
    return lines


def _status_panel(s, x, y, w, lines, phone=False):
    """Pulsing live dot + CURRENTLY BUILDING header + one arrow line per item. Returns the height."""
    size = 17
    pad = 20
    maxw = w - pad * 2 - 28
    rows = []
    for line in lines:
        rows += wrap(line, "f500", size, maxw) or [""]
    lh = 28 if phone else 27
    h = pad + 14 + 22 + len(rows) * lh + pad - 8
    s.card(x, y, w, h, "screen")
    s.add(f'<circle cx="{x + pad + 6}" cy="{y + pad + 7}" r="6" fill="{s.col("go")}" class="pulse"/>')
    s.text(x + pad + 22, y + pad + 14, "CURRENTLY BUILDING", "f700", 20, "on-screen")
    s.css.append(PULSE_CSS)
    arrow_w = text_width("\u2192 ", "m500", size)
    ly = y + pad + 14 + 22 + size * 0.8
    for row in rows:
        s.text(x + pad, ly, "\u2192", "m500", size, "go")
        s.text(x + pad + arrow_w + 4, ly, row, "f500", size, "on-screen")
        ly += lh
    return h


def _mission(t, data, P, phone=False):
    label = mission_label(data, P)
    gauges = _gauges(data)
    lines = _status_lines(data, P)
    if phone:
        W, gx, gw, gh, gap = 440, 26, 388, 132, 12
        s = Svg(W, 1000, t, label)  # height fixed below, before render
        s.board()
        s.text(26, 54, "Mission control", "f700", 30)
        s.text(414, 52, "redrawn nightly", "m400", 15, "muted", "end")
        y = 76
        for k, g in enumerate(gauges):
            _gauge(s, gx, y, gw, gh, g, GAUGE_FILLS[k], phone=True)
            y += gh + gap
        y -= gap
        ph = _status_panel(s, gx, y + 20, gw, lines, phone=True)
        s.h = y + 20 + ph + 20
    else:
        W, gx, gw, gh, gap = 880, 32, 190, 168, 18
        s = Svg(W, 1000, t, label)
        s.board()
        s.text(32, 54, "Mission control", "f700", 30)
        s.text(848, 52, f"redrawn every night \u00b7 {long_date(data['today'])}", "m400", 15, "muted", "end")
        y = 76
        for k, g in enumerate(gauges):
            _gauge(s, gx + k * (gw + gap), y, gw, gh, g, GAUGE_FILLS[k])
        y += gh + 20
        ph = _status_panel(s, gx, y, W - 64, lines)
        s.h = y + ph + 24
    return s


def mission_assets(data, P):
    return {
        "mission-dark.svg": _mission("dark", data, P),
        "mission-light.svg": _mission("light", data, P),
        "mission-phone-dark.svg": _mission("dark", data, P, phone=True),
        "mission-phone-light.svg": _mission("light", data, P, phone=True),
    }
