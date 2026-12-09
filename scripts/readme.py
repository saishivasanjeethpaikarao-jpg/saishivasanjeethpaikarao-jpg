# README.md from a template, so the numbers in every image's alt text stay current.
# Every image is a <picture> with a DARK <img> fallback: dark is the default, light is the conditional
# <source> for viewers who prefer a light scheme. Pictures in PHONE also get phone sources.
# Source order matters: the browser takes the first one whose media matches, so light+phone comes
# first, then phone (dark), then light, then the dark desktop <img>.
from datetime import date
from html import escape

import arcade, mission, snake, skyline
from board import board_label
from cards import app_fact, app_label, compact, compact_label, extra_apps, fmt, whoami_label
from graphs import graph_titles, last_days, title_of, total_of


PHONE = ("arcade", "mission", "github", "whoami")      # every picture that has a phone variant is called with phone=True


def line_title(data, today):
    return title_of(total_of(last_days(data, today)), "in the last 30 days")


def picture(name, width, alt, phone=False):
    a = f"assets/{name}"
    srcs = []
    if phone:
        srcs.append(f'<source media="(prefers-color-scheme: light) and (max-width: 600px)" srcset="{a}-phone-light.svg">')
        srcs.append(f'<source media="(max-width: 600px)" srcset="{a}-phone-dark.svg">')
    srcs.append(f'<source media="(prefers-color-scheme: light)" srcset="{a}-light.svg">')
    attr = f'height="{width[1:]}"' if width.startswith("h") else f'width="{width}"'
    return f'<picture>{"".join(srcs)}<img src="{a}-dark.svg" {attr} alt="{escape(alt, quote=True)}"></picture>'


def link(url, inner):
    return f'<a href="{url}">{inner}</a>'


def render(data, P):
    L = P["links"]
    out = [link(L["portfolio"]["url"], picture("arcade", "100%", arcade.arcade_label(data, P), "arcade" in PHONE)), ""]
    badges = []
    # order: LinkedIn, arenaai.in, portfolio, GitHub — the portfolio link sits right after arenaai.in
    for key, name in (("linkedin", "li"), ("arena", "arena"), ("portfolio", "portfolio"), ("github", "gh")):
        alt = f"{L[key]['label']} {L[key]['handle']}".strip()
        badges.append(link(L[key]["url"], picture(f"badge-{name}", "h44", alt)))
    out += ['<p align="center">', *badges, "</p>", ""]
    out += [picture("mission", "100%", mission.mission_label(data, P), "mission" in PHONE), ""]
    out += [picture("snake", "100%", snake.snake_label(data, P)), ""]
    out += [picture("skyline", "100%", skyline.skyline_label(data, P)), ""]
    out += [picture("github", "100%", board_label(data), "github" in PHONE), ""]
    for key, summary, total, title in graph_titles(data, date.fromisoformat(data["today"])):
        pic = picture(f"graph-{key}", "100%", title, True)
        if summary is None:
            out += [pic, ""]
        else:
            unit = "contribution" if total == 1 else "contributions"
            out += [f"<details><summary>{summary}: {fmt(total)} {unit}</summary>", "", pic, "", "</details>", ""]
    out += [picture("line-30d", "100%", line_title(data, date.fromisoformat(data["today"])), True), ""]
    out += [picture("whoami", "100%", whoami_label(data, P), "whoami" in PHONE), ""]
    out += [picture("label-ship", "100%", "What I ship", True), ""]
    apps = []
    for a in P["apps"]:
        alt = app_label(a, app_fact(a, data, P))
        apps.append(link(a["url"], picture(f"app-{a['id']}", "49%", alt, True)))
    out += ['<p align="center">', *apps, "</p>", ""]
    extras = extra_apps(data, P)
    minis = []
    for e in extras:
        minis.append(link(e["url"], picture(f"mini-{e['id']}", "49%", compact_label(e, data), True)))
    out += ['<p align="center">', *minis, "</p>", ""]
    if data["videos"]["videos"]:
        out += [picture("label-videos", "100%", "Latest videos", True), ""]
        vids = [link(f"https://www.youtube.com/watch?v={v['id']}", picture(f"video-{v['id']}", "32%", v["title"], True))
                for v in data["videos"]["videos"]]
        out += ['<p align="center">', *vids, "</p>", ""]
    out += [f'<p align="center"><sub>Numbers redrawn every night by a GitHub Action · '
            f'{link(L["arena"]["url"], "arenaai.in")} · {link(L["portfolio"]["url"], "saishivasanjeeth.pages.dev")} · '
            f'{link(L["linkedin"]["url"], "LinkedIn")} · {link(L["github"]["url"], "GitHub")}</sub></p>', ""]
    out += [f'<p align="center"><sub>Palette: {link("https://www.instagram.com/reel/DfAAFTxIjlP/", "@uxui_shrut 2026-10-27")} · '
            f'Midnight Black #030407 + Electric Cobalt Blue #1558CB + Acid Lime #DAFF24</sub></p>', ""]
    return "\n".join(out)
