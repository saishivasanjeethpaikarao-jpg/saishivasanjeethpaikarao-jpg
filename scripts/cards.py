# Draws the sticker-board cards (direction B), light and dark, from fetched data and profile.json.
# Every function returns an Svg; build.py renders and writes them. Layout sizes are in px of the SVG
# itself: boards are 880 wide, phone variants 440, app cards 440, video tiles 292.
import json
import os
from datetime import date

from svgkit import Svg, HERE, img_b64, mix, text_width, wrap

BRAND = json.load(open(os.path.join(HERE, "icons", "brand-icons.json"), encoding="utf8"))  # simple-icons paths, CC0

THEMES = ("light", "dark")
NBSP = " "


def fmt(n):
    return f"{n:,}"


def short_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b')}"


def long_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def fit_size(text, font, size, maxw, floor):
    """The largest size from `size` down to `floor` where the text fits maxw."""
    while size > floor and text_width(text, font, size) > maxw:
        size -= 1
    return size


# ---------------------------------------------------------------- shared pieces
def challenge_view(c):
    """What the hero bar, the whoami line and the alt texts say about the challenge from fetch_challenge(); None
    when there is no challenge to show. Three states: active (a live bar), finished (the most recent completed
    one, with its last logged count) and none (planned challenges are never shown as running).
    With a target the bar is the count over the target; without one it is "day N of D". Day 0 of an active
    challenge shows the count it started from (data.js platform start), never an invented one."""
    if not c or c.get("state") == "none":
        return None
    t, tg, cnt, day, days = c["title"], c.get("target"), c.get("count"), c["day"], c["days"]
    live = c["state"] == "active"
    plat = c.get("platform") or {}
    phrase = t
    if tg and plat.get("name") and plat.get("label") and t == f"Road to {tg['n']:,} on {plat['name']}":
        phrase = f"Road to {tg['n']:,} {plat['label']} on {plat['name']}"
    v = {"live": live, "title": t, "day": day, "days": days}
    if tg and cnt is not None:
        v["count"], v["pct"] = f"{fmt(cnt)} / {fmt(tg['n'])}", cnt / tg["n"]
        if live:
            v["note"] = f"day {day} of {days}, until {short_date(c['end'])}"
            v["alt"] = f"{t}: {fmt(cnt)} of {fmt(tg['n'])}."
            v["now"] = (phrase, f"{fmt(cnt)} after day {day} of {days}" if day else f"{fmt(cnt)} at the start, day 0 of {days}")
        else:
            v["note"] = "finished"
            v["alt"] = f"{t}: finished at {fmt(cnt)}."
            v["now"] = (phrase, f"finished at {fmt(cnt)}")
    elif live:
        v["count"], v["pct"], v["note"] = f"day {day} of {days}", day / days, f"until {short_date(c['end'])}"
        v["alt"] = f"{t}: day {day} of {days}."
        v["now"] = (t, f"day {day} of {days}")
    else:
        v["count"], v["pct"], v["note"] = f"{days} days", 1.0, "finished"
        v["alt"] = f"{t}: finished."
        v["now"] = (t, "finished")
    v["now_word"] = "Now" if live else "Last challenge"
    return v


def today_bar(s, x, y, label, count, pct, note, live=True):
    """The site's Today bar look: a white pill with a live dot, a label, a progress bar and a count.
    A finished challenge gets a still, grey dot."""
    w = 26 + text_width(label, "f700", 18) + 16 + 120 + 14 + text_width(count, "m500", 15) + 14 + text_width(note, "m400", 15) + 22
    s.rect(x + 4, y + 4, w, 44, "line", 99)
    s.rect(x, y, w, 44, "card", 99, "line", 2)
    cls = ' class="pulse"' if live else ""
    s.add(f'<circle cx="{x + 20}" cy="{y + 22}" r="5.5" fill="{s.col("go" if live else "muted")}"{cls}/>')
    cx = x + 36
    cx += s.text(cx, y + 28, label, "f700", 18) + 16
    s.rect(cx, y + 15, 120, 14, "card", 99, "text", 1.5)
    s.rect(cx + 1.5, y + 16.5, max(10, 117 * min(pct, 1)), 11, "go", 99)
    cx += 134
    cx += s.text(cx, y + 28, count, "m500", 15) + 14
    s.text(cx, y + 28, note, "m400", 15, "muted")
    if live:
        s.css.append(PULSE_CSS)
    return w


PULSE_CSS = ("@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}.pulse{animation:pulse 1.6s ease-in-out infinite}"
             "@media (prefers-reduced-motion:reduce){.pulse{animation:none}}")


def sticker_link(s, x, y, w, h, size, text, rot=5):
    cx, cy = x + w / 2, y + h / 2
    s.add(f'<g transform="rotate({rot} {cx} {cy})">')
    s.rect(x + 4, y + 4, w, h, "line", 10)
    s.rect(x, y, w, h, "pop", 10, "line", 2)
    s.text(cx, cy + size * 0.36, text, "f700", size, "on-pop", "middle")
    s.add("</g>")


TAGS = [("AI products", "x", "text"), ("TypeScript", "bd", "text"), ("AI agents", "lx", "text"),
        ("Arena AI", "yt", "on-yt")]  # (label, fill, text colour): the lime tag takes dark ink


def name_line(s, x, base, size, name):
    """'Hi, I'm <name>' with the name on a lime highlight. The prefix stays in body ink; only the name
    takes the dark on-yt ink, so it reads on the lime in both themes."""
    w0 = text_width("Hi, I'm ", "f700", size)
    wz = text_width(name, "f700", size)
    s.rect(x + w0 - size * 0.14, base - size * 0.93, wz + size * 0.28, size * 1.2, "yt", size * 0.2)
    s.text(x, base, "Hi, I'm ", "f700", size)
    s.text(x + w0, base, name, "f700", size, "on-yt")


def name_line_2(s, x, y1, y2, size, first, second):
    """Two-line 'Hi, I'm <first>' / '<second>' with each name part on a highlight, for a name too long
    for one line. Baselines y1/y2 must be far enough apart that the highlight bars do not overlap.
    Each name part takes the dark on-yt ink; the 'Hi, I'm' prefix stays in body ink."""
    w0 = text_width("Hi, I'm ", "f700", size)
    w1 = text_width(first, "f700", size)
    s.rect(x + w0 - size * 0.14, y1 - size * 0.93, w1 + size * 0.28, size * 1.2, "yt", size * 0.2)
    s.text(x, y1, "Hi, I'm ", "f700", size)
    s.text(x + w0, y1, first, "f700", size, "on-yt")
    w2 = text_width(second, "f700", size)
    s.rect(x - size * 0.14, y2 - size * 0.93, w2 + size * 0.28, size * 1.2, "yt", size * 0.2)
    s.text(x, y2, second, "f700", size, "on-yt")


def hero_label(P, data):
    return f"Hi, I'm {P['name']}. {P['tagline']['value']}"


# ---------------------------------------------------------------- hero
# The hero carries no challenge progress bar (owner, 2026-11-24); the challenge shows in the whoami "now" lines.
# The name is two lines (profile.json hero_name): the full name does not fit on one line at 58 px.
def hero(t, data, P):
    s = Svg(880, 260, t, hero_label(P, data))
    s.board()
    s.zlogo(40, 42, 104)
    x0 = 172
    first, second = P["hero_name"]
    name_line_2(s, x0, 92, 164, 58, first, second)
    tag = P["tagline"]["value"]
    s.text(x0, 200, tag, "f500", fit_size(tag, "f500", 21, 880 - x0 - 40, 18), "muted")
    cx = x0
    for label, fill, tcol in TAGS:
        cx += s.chip(cx, 216, label, fill, "f600", 15, 32, 13, 2, 9, 3, tcol) + 14
    stext = P["links"]["arena"]["label"]
    sw = text_width(stext, "f700", 20) + 36
    sticker_link(s, 880 - sw - 24, 34, sw, 44, 20, stext)
    return s


# ---------------------------------------------------------------- badges
def badge(t, label, handle, fill, icon=None, icon_file=None):
    """A link pill. icon is a key of brand-icons.json (a real brand mark, drawn in ink) or "play";
    icon_file is a real logo image under scripts/ (the owner's own portfolio mark, the Arena mark)."""
    w = 26 + (30 if (icon or icon_file) else 0) + text_width(label, "f600", 17) + (10 + text_width(handle, "m400", 15) if handle else 0) + 10
    s = Svg(int(w) + 8, 46, t, f"{label} {handle}".strip())
    s.rect(4, 7, w - 4, 36, "line", 10)
    s.rect(1, 3, w - 4, 36, fill, 10, "line", 2)
    x = 15
    if icon == "play":
        s.rect(x, 12, 24, 18, "card", 5, "line", 1.5)
        s.add(f'<path d="M{x + 9} 16 L{x + 17} 21 L{x + 9} 26 Z" fill="{s.col("text")}"/>')
        x += 32
    elif icon in BRAND:
        s.add(f'<g transform="translate({x} 13) scale({20 / 24:.3f})"><path d="{BRAND[icon]}" fill="{s.col("text")}"/></g>')
        x += 30
    elif icon_file:
        s.image(x, 12, 22, 22, img_b64(os.path.join(HERE, icon_file)), 6, stroke=False)
        x += 30
    x += s.text(x, 27, label, "f600", 17) + 10
    if handle:
        s.text(x, 26, handle, "m400", 15)
    return s


# ---------------------------------------------------------------- whoami terminal
def terminal_rows(lines, size, maxw):
    """Wraps terminal lines to maxw. A one-run line wraps plainly; a [prefix, text] line (the arrows)
    wraps with a hanging indent, so continuation rows line up under the text."""
    rows = []
    for line in lines:
        plain = "".join(t for t, _, _ in line) if line else ""
        if line is None or text_width(plain, "m400", size) <= maxw:
            rows.append(line)
        elif len(line) == 1:
            rows += [[(part, line[0][1], line[0][2])] for part in wrap(plain, "m400", size, maxw)]
        elif len(line) == 2:
            (p, pf, pfont), (t, tf, tfont) = line
            parts = wrap(t, "m400", size, maxw - text_width(p, "m400", size))
            rows.append([(p, pf, pfont), (parts[0], tf, tfont)])
            rows += [[(" " * len(p), tf, None), (part, tf, tfont)] for part in parts[1:]]
        else:
            rows.append(line)
    return rows


def terminal_height(lines, size, lh, w, pad=24):
    rows = terminal_rows(lines, size, w - pad * 2)
    return int(38 + pad + size * 0.7 + sum(lh * 0.45 if r is None else lh for r in rows) - lh * 0.2 + pad)


def _terminal(s, x, y, w, h, title, lines, size, lh, pad=24):
    s.rect(x + 4, y + 4, w, h, "line", 14)
    s.rect(x, y, w, h, "screen", 14, "line", 2)
    s.add(f'<line x1="{x}" y1="{y + 38}" x2="{x + w}" y2="{y + 38}" stroke="{s.col("line")}" stroke-width="2"/>')
    for i, c in enumerate(("pop", "rd", "go")):
        s.add(f'<circle cx="{x + 22 + i * 20}" cy="{y + 19}" r="6" fill="{s.col(c)}" stroke="{s.col("line")}" stroke-width="1.5"/>')
    s.text(x + w / 2, y + 25, title, "m400", 15, "on-screen-muted", "middle")
    ly = y + 38 + pad + size * 0.7
    maxw = w - pad * 2
    for line in terminal_rows(lines, size, maxw):
        if line is None:
            ly += lh * 0.45
            continue
        s.tspans(x + pad, ly, line, "m400", size)
        ly += lh
    cx = x + pad + text_width("$ ", "m500", size)
    s.rect(cx, ly - lh - size * 0.8, size * 0.55, size * 1.05, "on-screen", 1, extra='class="cur"')
    s.css.append("@keyframes blink{50%{opacity:0}}.cur{animation:blink 1.1s steps(1) infinite}"
                 "@media (prefers-reduced-motion:reduce){.cur{animation:none}}")


# the whoami line now comes from profile.json (whoami_line)


def whoami_lines(data, P, phone=False):
    v = challenge_view(data["challenge"])
    now = list(P["now"])
    who = ([[(P["name"].lower(), "on-screen", "m500")],
            [(P["role"], "on-screen-muted", None)],
            [(P["location"]["value"], "on-screen-muted", None)]] if phone else
           [[(P["name"].lower(), "on-screen", "m500"), (f"  ·  {P['role']}  ·  {P['location']['value']}", "on-screen-muted", None)]])
    L = [
        [("$ ", "pop", "m500"), ("whoami", "on-screen", "m500")],
        *who,
        [(P["whoami_line"]["value"], "on-screen-muted", None)],
        None,
        [("$ ", "pop", "m500"), ("cat now.txt", "on-screen", "m500")],
    ]
    if v:
        L.append([("→ ", "go", None), (f"{v['now'][0]}: {v['now'][1]}", "on-screen-muted", None)])
    L += [[("→ ", "go", None), (n, "on-screen-muted", None)] for n in now]
    return L, now


def whoami_label(data, P):
    v = challenge_view(data["challenge"])
    _, now = whoami_lines(data, P)
    lead = f"{v['now_word']}: {v['now'][0]}, {v['now'][1]}. " if v else "Now: "
    return f"whoami: {P['name'].lower()}, {P['role']}, {P['location']['value']}. {P['whoami_line']['value']} " + lead + ". ".join(now) + "."


def whoami(t, data, P):
    L, _ = whoami_lines(data, P)
    L += [[("$ ", "pop", "m500")]]
    h = terminal_height(L, 18, 29, 826)
    s = Svg(880, h + 44, t, whoami_label(data, P))
    s.board()
    _terminal(s, 24, 22, 826, h, f"{P['name'].lower()}@{P['location']['value'].split(',')[0].lower()}: ~", L, 18, 29)
    return s


# ---------------------------------------------------------------- section labels
def label(t, title, chip, fill, chip_fill):
    s = Svg(880, 66, t, title)
    w = text_width(title, "f700", 28) + 36
    s.add(f'<g transform="rotate(-1.2 {12 + w / 2} 33)">')
    s.rect(16, 14, w, 44, "line", 12)
    s.rect(12, 10, w, 44, fill, 12, "line", 2)
    s.text(30, 42, title, "f700", 28)
    s.add("</g>")
    if chip:
        s.chip(w + 36, 20, chip, chip_fill, "m500", 15, 30, 11)
    return s


# ---------------------------------------------------------------- app cards
def arrow(s, x, y, size=30):
    """Pop square button with an up-right arrow, the one loud colour on a card."""
    s.rect(x + 2, y + 2, size, size, "line", 8)
    s.rect(x, y, size, size, "pop", 8, "line", 2)
    c = s.col("on-pop")
    m = size * 0.3
    e = size - m
    s.add(f'<path d="M{x + m:.1f} {y + e:.1f} L{x + e:.1f} {y + m:.1f} M{x + m + 2:.1f} {y + m:.1f} H{x + e:.1f} V{y + e - 2:.1f}" '
          f'stroke="{c}" stroke-width="2.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')


def app_fact(a, data, P):
    """The mono fact line of an app card, in parts; a part that cannot be filled with a real value is left out."""
    repo = data["repos"]["repos"].get(a.get("repo", ""), {})
    mv = data["appstore"]
    parts = []
    for key in a["fact"]:
        if key == "tag" and repo.get("tag"):
            parts.append(repo["tag"])
        elif key == "downloads" and repo.get("downloads") is not None and a.get("repo"):
            parts.append(f"{fmt(repo['downloads'])} downloads")
        elif key == "stars" and repo.get("stars"):
            parts.append(f"{fmt(repo['stars'])} stars")
        elif key == "martva_downloads":
            parts.append(f"{P['martva_downloads']['value']} downloads")
        elif key == "rating":
            if mv["martva_count"] > 0:
                parts.append(f"{mv['martva_rating']:.1f} from {mv['martva_count']} ratings")
        elif key not in ("tag", "downloads", "stars"):
            parts.append(key)
    return parts


def app_label(a, parts):
    return f"{a['name']}: {a['line']} {a['status'].capitalize()}, {', '.join(parts)}."


def app(t, a, data, P):
    """A flagship card. With a real screenshot (a["shot"]) the card grows to 352 and shows the shot as a
    band under the header; without one it stays the classic 304. The shot is always the project's own
    image — a repo screenshot, its og render, or its evaluation chart — never a stand-in."""
    parts = app_fact(a, data, P)
    shot = a.get("shot")
    H = 352 if shot else 304
    s = Svg(440, H, t, app_label(a, parts))
    s.board(stroke=False)
    x, y, w, h = 16, 16, 408, H - 32
    s.card(x, y, w, h, mix(s.col(a["tint"]), s.col("card"), 0.38))
    s.image(x + 20, y + 24, 72, 72, img_b64(os.path.join(HERE, a["icon"])), 16)
    nx = x + 108
    size = fit_size(a["name"], "f700", 28, w - 108 - 20, 20)
    s.text(nx, y + 66, a["name"], "f700", size)
    s.chip(nx, y + 76, a["status"], "go", "m500", 13, 24, 10, 1.5, 12, 0, "#062b16")
    arrow(s, x + w - 46, y + 14, 28)
    if shot:
        s.image(x + 20, y + 108, w - 40, 96, img_b64(os.path.join(HERE, shot)), 10)
        desc_y, chips_y, fact_y = y + 228, y + 272, y + 312
    else:
        desc_y, chips_y, fact_y = y + 134, y + 186, y + 246
    lines = wrap(a["line"], "f500", 19, w - 40)
    if len(lines) > 2:
        raise ValueError(f"{a['name']}: description needs {len(lines)} lines, shorten it")
    ly = desc_y
    for line in lines:
        s.text(x + 20, ly, line, "f500", 19)
        ly += 26
    cx = x + 20
    for lab, fill in a["chips"]:
        cx += s.chip(cx, chips_y, lab, fill, "m500", 13, 26, 9) + 8
    text = "  ·  ".join(parts)
    while len(parts) > 1 and text_width(text, "m400", 15) > w - 40:
        parts = parts[:-1]
        text = "  ·  ".join(parts)
    s.text(x + 20, fact_y, text, "m400", 15, "muted")
    return s


# ---------------------------------------------------------------- compact project cards
FLAGSHIP_REPOS = {"arena-teachboard", "StudyOS", "hengseng-sentiment-agent"}
COMPACT_TINTS = ["bd", "lx", "li", "rd", "x"]


def extra_apps(data, P):
    """Every public repo that is not a flagship card, as compact entries: stars first, then A-Z.
    Description, language, stars, tag and downloads come from the fetched repo data, never typed."""
    repos = data["repos"]["repos"]
    out = []
    names = sorted((n for n in repos if n not in FLAGSHIP_REPOS),
                   key=lambda n: (-repos[n].get("stars", 0), n.lower()))
    for k, name in enumerate(names):
        r = repos[name]
        out.append({
            "id": name,
            "repo": name,
            "name": name,
            "display": "DEADLINE-GUARDIAN (in progress)" if name == "DEADLINE-GUARDIAN" else name,
            "name_phone": "My Profile" if name == "saishivasanjeethpaikarao-jpg" else name,
            "url": f"https://github.com/{P['user']}/{name}",
            "language": r.get("language") or "",
            "icon": P.get("extra_icons", {}).get(name),
            "tint": COMPACT_TINTS[k % len(COMPACT_TINTS)],
        })
    return out


def compact_desc(e, data):
    """The description line of a compact card: the repo's real description, or a real fallback —
    release tag/downloads when they exist, else a plain true line. Never an invented description."""
    r = data["repos"]["repos"].get(e["repo"], {})
    desc = (r.get("description") or "").strip()
    if desc:
        return desc
    tag, dl = r.get("tag"), r.get("downloads") or 0
    if tag and dl:
        return f"Latest release {tag} · {fmt(dl)} downloads"
    if tag:
        return f"Latest release {tag}"
    if dl:
        return f"{fmt(dl)} release downloads"
    return "A public project on GitHub."


def compact_label(e, data):
    r = data["repos"]["repos"].get(e["repo"], {})
    lang = (r.get("language") or "").strip()
    stars = r.get("stars") or 0
    tail = f" {lang}" if lang else ""
    tail += f", {stars} star{'s' if stars != 1 else ''}" if stars else ""
    return f"{e['display']}: {compact_desc(e, data)}{tail}."


def compact(t, e, data, P):
    """A compact card for an extra repo: real logo (or a drawn letter tile when the repo has none),
    name, language + release chips, and the real description."""
    r = data["repos"]["repos"].get(e["repo"], {})
    s = Svg(440, 156, t, compact_label(e, data))
    s.board(stroke=False)
    x, y, w, h = 16, 16, 408, 124
    s.card(x, y, w, h, mix(s.col(e["tint"]), s.col("card"), 0.30))
    if e.get("icon"):
        s.image(x + 20, y + 20, 52, 52, img_b64(os.path.join(HERE, e["icon"])), 12)
    else:
        s.rect(x + 22, y + 22, 48, 48, e["tint"], 12, "line", 2)
        s.text(x + 46, y + 22 + 24 + 28 * 0.36, e["name"][0].upper(), "f700", 28, "text", "middle")
    nx = x + 88
    stars = r.get("stars") or 0
    avail = w - 88 - 20 - (64 if stars else 0)
    size = fit_size(e["display"], "f700", 22, avail, 15)
    s.text(nx, y + 44, e["display"], "f700", size)
    if stars:
        s.text(x + w - 20, y + 44, f"{stars} star{'s' if stars != 1 else ''}", "m500", 15, "muted", "end")
    cx = nx
    lang = (r.get("language") or "").strip()
    if lang:
        cx += s.chip(cx, y + 56, lang, "card", "m500", 12, 22, 8) + 8
    if r.get("tag"):
        cx += s.chip(cx, y + 56, r["tag"], "card", "m500", 12, 22, 8) + 8
    lines = wrap(compact_desc(e, data), "f500", 15, w - 40)
    if len(lines) > 2:
        lines = lines[:2]
        while text_width(lines[1] + "...", "f500", 15) > w - 40:
            lines[1] = lines[1].rsplit(" ", 1)[0]
        lines[1] += "..."
    ly = y + 94
    for line in lines:
        s.text(x + 20, ly, line, "f500", 15, "muted")
        ly += 20
    return s


# ---------------------------------------------------------------- video tiles
def video(t, v):
    s = Svg(292, 296, t, f"{v['title']}, {long_date(v['date'])}")
    s.board(stroke=False)
    x, y, w, h = 14, 14, 264, 268
    s.card(x, y, w, h, "card", 16)
    s.image(x + 12, y + 12, w - 24, 135, v["thumb"], 10)
    px, py = x + w - 36, y + 122
    s.add(f'<circle cx="{px + 2}" cy="{py + 2}" r="16" fill="{s.col("line")}"/><circle cx="{px}" cy="{py}" r="16" fill="{s.col("pop")}" '
          f'stroke="{s.col("line")}" stroke-width="2"/><path d="M{px - 4} {py - 8} L{px + 8} {py} L{px - 4} {py + 8} Z" fill="{s.col("on-pop")}"/>')
    lines = wrap(v["title"], "f600", 18, w - 24)
    if len(lines) > 2:
        lines = lines[:2]
        while text_width(lines[1] + "...", "f600", 18) > w - 24:
            lines[1] = lines[1].rsplit(" ", 1)[0]
        lines[1] += "..."
    ly = y + 176
    for line in lines:
        s.text(x + 12, ly, line, "f600", 18)
        ly += 23
    s.text(x + 12, y + h - 16, f"{long_date(v['date'])}  ·  YouTube", "m400", 13, "muted")
    return s
