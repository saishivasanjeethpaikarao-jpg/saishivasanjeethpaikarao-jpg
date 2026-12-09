# The contribution skyline: a 3D isometric city built from the year's contributions.
# One building per month (Jan..Dec of the current year, from data["contrib"]["days"]),
# height proportional to that month's contributions, tallest month at max height.
# Each building is a top rhombus + left face + right face in token colours; a few lime
# windows flicker gently via CSS. No JavaScript.
from calendar import month_abbr
from datetime import date

from cards import fmt
from svgkit import Svg, mix, text_width

W = 880
HW = 22              # half-width of a building footprint (iso 2:1, so dy = HW / 2)
DY = 11
MAX_H = 150          # height of the tallest month's building
MIN_H = 8            # every month with contributions still shows a stub

WIN_CSS = ("@keyframes winflicker{0%,100%{opacity:1}50%{opacity:.2}}"
           ".win{animation:winflicker 2.4s ease-in-out infinite}"
           "@media (prefers-reduced-motion:reduce){.win{animation:none}}")


def _months(data):
    """[(month number, total)] for Jan..Dec of the year the data covers, plus that year."""
    days = data["contrib"]["days"]
    today = data.get("today")
    if today:
        year = int(today[:4])
    elif days:
        year = max(int(k[:4]) for k in days)
    else:
        year = date.today().year
    out = []
    for m in range(1, 13):
        prefix = f"{year}-{m:02d}-"
        out.append((m, sum(v for k, v in days.items() if k.startswith(prefix))))
    return year, out


def _total(data):
    return sum(v for _, v in _months(data)[1])


def skyline_label(data, P):
    year, months = _months(data)
    total = sum(v for _, v in months)
    m, mv = max(months, key=lambda kv: kv[1])
    return (f"Skyline of {fmt(total)} contributions in {year}: one building per month, "
            f"tallest {month_abbr[m]} with {fmt(mv)}.")


def _title(s, x, ty, total):
    """'2,023 contributions, one skyline' with the number on a lime highlight."""
    num, suffix = fmt(total), " contributions, one skyline"
    w1 = text_width(num, "f700", 24)
    s.rect(x - 24 * 0.14, ty - 24 * 0.93, w1 + 24 * 0.28, 24 * 1.2, "yt", 24 * 0.2)
    s.text(x, ty, num, "f700", 24, "on-yt")
    s.text(x + w1 + 8, ty, suffix, "m400", 18)


def _building(s, x0, ground, h, delay):
    """One isometric building centred at (x0, ground): top rhombus, left cobalt face,
    right dark-navy face, plus a few flickering lime windows. Returns nothing."""
    pop = s.col("pop")
    light = s.col("card") if s.theme == "light" else s.col("text")
    top_fill = mix(pop, light, 0.35)          # lightest face
    right_fill = mix(pop, s.col("line"), 0.55)  # darkest face (line is near-black both themes)
    line = s.col("line")
    # top rhombus, raised by h
    top = [(x0, ground - DY - h), (x0 + HW, ground - h), (x0, ground + DY - h), (x0 - HW, ground - h)]
    left = [(x0 - HW, ground - h), (x0, ground + DY - h), (x0, ground + DY), (x0 - HW, ground)]
    right = [(x0, ground + DY - h), (x0 + HW, ground - h), (x0 + HW, ground), (x0, ground + DY)]

    def poly(pts, fill):
        p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        return (f'<polygon points="{p}" fill="{fill}" stroke="{line}" stroke-width="1.5" '
                f'stroke-linejoin="round"/>')

    s.add(poly(left, pop))
    s.add(poly(right, right_fill))
    s.add(poly(top, top_fill))

    # lime windows: small parallelograms on the faces, staggered flicker
    if h >= 30:
        rows = [0.30, 0.62] + ([0.88] if h >= 120 else [])
        k = 0
        for vf in rows:
            for face, e1 in (("left", (3.2, 1.6)), ("right", (3.2, -1.6))):
                # centre of the window: halfway across the face, vf of the way down
                if face == "left":
                    cx = x0 - HW + 0.5 * HW
                    cy = ground - h + 0.5 * DY + vf * h
                else:
                    cx = x0 + HW - 0.5 * HW
                    cy = ground - h + 0.5 * DY + vf * h
                pts = [(cx - e1[0], cy - e1[1] - 4.5), (cx + e1[0], cy + e1[1] - 4.5),
                       (cx + e1[0], cy + e1[1] + 4.5), (cx - e1[0], cy - e1[1] + 4.5)]
                p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
                s.add(f'<polygon points="{p}" fill="{s.col("yt")}" class="win" '
                      f'style="animation-delay:{delay + k * 0.35:.2f}s"/>')
                k += 1


def _skyline(t, data, P):
    year, months = _months(data)
    total = sum(v for _, v in months)
    label = skyline_label(data, P)
    tallest_m, tallest_v = max(months, key=lambda kv: kv[1])

    cx, cy, cw = 28, 28, 824
    ty = cy + 16 + 24                        # title baseline
    slot = (cw - 32) / 12
    ground = cy + 16 + 24 + 26 + MAX_H + DY + 8   # tallest count label clears the title
    line_y = ground + DY                     # ground line
    month_y = line_y + 20                    # month-label baseline
    foot_y = month_y + 26                    # footer baseline
    inner = foot_y + 16 - cy
    s = Svg(W, int(cy + inner + 28), t, label)
    s.board()
    s.rect(cx + 4, cy + 4, cw, inner, "line", 16)
    s.rect(cx, cy, cw, inner, "card", 16, "line", 2)
    _title(s, cx + 16, ty, total)
    s.css.append(WIN_CSS)

    for i, (m, v) in enumerate(months):
        x0 = cx + 16 + slot * (i + 0.5)
        h = MAX_H * v / tallest_v if tallest_v else 0
        if v > 0:
            h = max(h, MIN_H)
        s.text(x0, ground - DY - h - 8, fmt(v), "m500", 12, "text", "middle")
        _building(s, x0, ground, h, delay=i * 0.2)
        s.text(x0, month_y, month_abbr[m], "m400", 12, "muted", "middle")

    s.add(f'<line x1="{cx + 16}" y1="{line_y}" x2="{cx + cw - 16}" y2="{line_y}" '
          f'stroke="{s.col("muted")}" stroke-width="2"/>')
    s.text(cx + 16, foot_y, f"Tallest month: {month_abbr[tallest_m]} — {fmt(tallest_v)} contributions",
           "m400", 14, "muted")
    s.text(cx + cw - 16, foot_y, "One building per month", "m400", 14, "muted", "end")
    return s


def skyline_assets(data, P):
    """{asset name: Svg} for the dark and light skyline."""
    return {f"skyline-{t}.svg": _skyline(t, data, P) for t in ("dark", "light")}
