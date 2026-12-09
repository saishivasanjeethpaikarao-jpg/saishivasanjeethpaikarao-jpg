# The contribution-grid snake: an animated snake eating the year's contribution grid.
# One grid cell per day (GitHub-style, weeks as columns, Sunday on top), coloured by level
# via graphs.level_colors; the snake walks the cells in chronological order on a
# boustrophedon path (down one week, up the next) with SMIL <animateMotion>.
# Only the snake and the food dots animate, so the file stays small. No JavaScript.
from datetime import date, timedelta

from cards import fmt
from graphs import level_colors, level_of, sunday_of
from svgkit import Svg, text_width

W = 880
DUR = 24.0            # seconds for one full lap of the grid
BODY = 7              # trailing body dots behind the head
FOOD_N = 5            # lime food dots on the biggest days

FOOD_CSS = ("@keyframes foodpulse{0%,100%{opacity:1;transform:scale(1)}"
            "50%{opacity:.3;transform:scale(.7)}}"
            ".food{animation:foodpulse 1.8s ease-in-out infinite;transform-box:fill-box;transform-origin:center}"
            "@media (prefers-reduced-motion:reduce){.food{animation:none}}")


def _grid(data):
    """[(date, count, col, row)] for every day in the grid, in chronological order."""
    g = data["contrib"]["grid"]
    first = date.fromisoformat(g["first"])
    base = sunday_of(first)
    out = []
    for i, cnt in enumerate(g["counts"]):
        d = first + timedelta(days=i)
        out.append((d, cnt, (d - base).days // 7, (d.weekday() + 1) % 7))
    return first, out


def _total(data):
    return sum(c for _, c, _, _ in _grid(data)[1])


def snake_label(data, P):
    return f"The snake ate {fmt(_total(data))} contributions in the last year."


def _title(s, x, ty, total):
    """'The snake ate 2,023 contributions' with the number on a lime highlight."""
    prefix, num, suffix = "The snake ate ", fmt(total), " contributions"
    w0 = text_width(prefix, "f700", 24)
    w1 = text_width(num, "f700", 24)
    s.rect(x + w0 - 24 * 0.14, ty - 24 * 0.93, w1 + 24 * 0.28, 24 * 1.2, "yt", 24 * 0.2)
    s.text(x, ty, prefix, "f700", 24)
    s.text(x + w0, ty, num, "f700", 24, "on-yt")
    s.text(x + w0 + w1 + 8, ty, suffix, "m400", 18)


def _snake(t, data, P):
    total = _total(data)
    first, cells = _grid(data)
    label = snake_label(data, P)
    ncols = max(c for _, _, c, _ in cells) + 1
    top = max(c for _, c, _, _ in cells)

    cx, cy, cw = 28, 28, 824
    gx = cx + 16
    px = (cw - 32) / ncols
    py = px
    cell = px - 2.4
    ty = cy + 16 + 24                       # title baseline
    label_y = ty + 30                        # month-label baseline
    gy = ty + 38                             # grid top
    grid_h = 7 * py - (py - cell)
    foot_y = gy + grid_h + 12 + 16           # footer baseline
    inner = foot_y + 16 - cy
    s = Svg(W, int(cy + inner + 28), t, label)
    lv = level_colors(s)
    s.board()
    s.rect(cx + 4, cy + 4, cw, inner, "line", 16)
    s.rect(cx, cy, cw, inner, "card", 16, "line", 2)
    _title(s, cx + 16, ty, total)

    # month labels above the grid, same rule as graphs.draw_cells
    base = sunday_of(first)
    last_date = cells[-1][0]
    last_end, prev_month = -99, None
    for col in range(ncols):
        mid = min(max(base + timedelta(days=7 * col + 3), first), last_date)
        if mid.month == prev_month:
            continue
        lx = gx + col * px
        if lx > last_end + 6:
            s.text(lx, label_y, mid.strftime("%b"), "m400", 12, "muted")
            last_end, prev_month = lx + text_width("Mar", "m400", 12), mid.month

    # the grid itself: one rect per day, coloured by level
    def centre(col, row):
        return gx + col * px + cell / 2, gy + row * py + cell / 2

    rects = []
    by_col = {}
    for d, cnt, col, row in cells:
        x, y = centre(col, row)
        rects.append(f'<rect x="{x - cell / 2:.1f}" y="{y - cell / 2:.1f}" width="{cell:.1f}" '
                     f'height="{cell:.1f}" rx="2.5" fill="{lv[level_of(cnt, top)]}"/>')
        by_col.setdefault(col, []).append((row, x, y))
    s.add("".join(rects))

    # food: lime dots on the biggest contribution days
    days = data["contrib"]["days"]
    biggest = sorted(days.items(), key=lambda kv: -kv[1])[:FOOD_N]
    pos = {d.isoformat(): centre(col, row) for d, _, col, row in cells}
    s.css.append(FOOD_CSS)
    for k, (iso, cnt) in enumerate(biggest):
        if iso not in pos:
            continue
        fx, fy = pos[iso]
        s.add(f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="5.5" fill="{s.col("yt")}" '
              f'stroke="{s.col("line")}" stroke-width="1.5" class="food" '
              f'style="animation-delay:{k * 0.45:.2f}s"><title>{cnt} contributions on {iso}</title></circle>')

    # the snake path: boustrophedon through the cell centres in chronological order
    order = []
    for col in range(ncols):
        rows = sorted(by_col.get(col, []), key=lambda r: r[0], reverse=(col % 2 == 1))
        order.extend((x, y) for _, x, y in rows)
    path = f"M{order[0][0]:.1f} {order[0][1]:.1f}" + "".join(f" L{x:.1f} {y:.1f}" for x, y in order[1:])
    step = DUR / len(order)
    sx, sy = order[0]
    head_r = cell / 2 + 1.2
    s.add(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{head_r:.1f}" fill="{s.col("yt")}" '
          f'stroke="{s.col("line")}" stroke-width="1.5">'
          f'<animateMotion dur="{DUR:.0f}s" repeatCount="indefinite" path="{path}"/></circle>')
    for k in range(1, BODY + 1):
        r = head_r - 0.7 - k * 0.35
        op = 0.95 - k * 0.06
        s.add(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r:.1f}" fill="{s.col("pop")}" opacity="{op:.2f}">'
              f'<animateMotion dur="{DUR:.0f}s" repeatCount="indefinite" begin="{k * step:.3f}s" '
              f'path="{path}"/></circle>')

    # footer: note on the left, Less/More legend on the right (as in graphs.py)
    s.text(cx + 16, foot_y, "One dot per day · the snake walks the year in order", "m400", 14, "muted")
    lw = text_width("Less", "m400", 14) + 8 + 5 * 17 + 5 + text_width("More", "m400", 14)
    lx = cx + cw - 16 - lw
    lx += s.text(lx, foot_y, "Less", "m400", 14, "muted") + 8
    for k in range(5):
        s.rect(lx + k * 17, foot_y - 13, 13, 13, lv[k], 3)
    s.text(lx + 5 * 17 + 5, foot_y, "More", "m400", 14, "muted")
    return s


def snake_assets(data, P):
    """{asset name: Svg} for the dark and light snake."""
    return {f"snake-{t}.svg": _snake(t, data, P) for t in ("dark", "light")}
