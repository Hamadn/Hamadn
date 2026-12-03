#!/usr/bin/env python3
"""Generate the bento profile board (wide + narrow, dark + light) and the README.

Usage:
    python3 bento/build.py

Writes bento/bento.svg, bento/bento-light.svg, bento/bento-mobile.svg,
bento/bento-mobile-light.svg and README.md at the repo root.
The avatar is embedded as a data URI so each board stays a single file.
"""
from __future__ import annotations

import base64
import html
import urllib.request
from pathlib import Path

OUT = Path(__file__).parent
PAD = 6
RX = 20
CELL_W, CELL_H = 288, 232

GITHUB_STACK = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace"

DARK = dict(
    bg_top="#171b28", bg_bot="#11141d", stroke="#252b3d",
    ink="#d7e0ff", bright="#e8efff", muted="#8591b5", dim="#4d5878",
    chip_bg="#1e2436", node_bg="#1b2133", accent="#82aaff", good="#c3e88d",
    board="#0d1117", board_stroke="#1b2130",
)
LIGHT = dict(
    bg_top="#ffffff", bg_bot="#f4f7fc", stroke="#e2e8f4",
    ink="#26304a", bright="#0f172a", muted="#5c6784", dim="#9aa4bd",
    chip_bg="#eef2fa", node_bg="#eef2fa", accent="#2456c9", good="#2f7d1c",
    board="#f7f9fd", board_stroke="#e4e9f3",
)


class Theme:
    def __init__(self, d, key):
        self.__dict__.update(d)
        self.key = key
        self.uid = 0

    def text(self, x, y, s, size=12, fill=None, weight=400, anchor="start",
             mono=False, ls=0, opacity=1.0):
        fam = MONO if mono else GITHUB_STACK
        fill = self.ink if fill is None else fill
        return (
            f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" '
            f'letter-spacing="{ls}" opacity="{opacity}">{html.escape(s, quote=True)}</text>'
        )

    def chip(self, x, y, w, label, h=27, size=11):
        return (
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{self.chip_bg}" stroke="{self.stroke}"/>'
            + self.text(x + 21, y + h / 2 + 3.8, label, size, self.ink, 450)
        )

    def card(self, w, h, body, label=None):
        self.uid += 1
        uid = self.uid
        x, y = PAD, PAD
        cw, ch = w - 2 * PAD, h - 2 * PAD
        head = ""
        if label:
            head = self.text(x + 22, y + 32, label, 11, self.muted)
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img">
<defs>
  <linearGradient id="bg{uid}{self.key}" x1="0" y1="0" x2="0.35" y2="1">
    <stop offset="0" stop-color="{self.bg_top}"/>
    <stop offset="1" stop-color="{self.bg_bot}"/>
  </linearGradient>
  <clipPath id="clip{uid}{self.key}"><rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="{RX}"/></clipPath>
</defs>
<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="{RX}" fill="url(#bg{uid}{self.key})"/>
<rect x="{x + 0.5}" y="{y + 0.5}" width="{cw - 1}" height="{ch - 1}" rx="{RX}" stroke="{self.stroke}"/>
{head}
{body}
</svg>
'''


def avatar_bytes() -> bytes:
    """Use a local avatar.png, downloading the GitHub avatar once if missing."""
    path = OUT / "avatar.png"
    if not path.exists():
        urllib.request.urlretrieve("https://github.com/Hamadn.png?size=320", path)
    return path.read_bytes()


def avatar(t: Theme, cx, cy, r):
    b64 = base64.b64encode(avatar_bytes()).decode()
    return (
        f'<image href="data:image/jpeg;base64,{b64}" x="{cx - r}" y="{cy - r}" '
        f'width="{2 * r}" height="{2 * r}" clip-path="url(#av{t.key})" preserveAspectRatio="xMidYMid slice"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t.accent}" stroke-opacity="0.45"/>'
    )


def avatar_defs(key, cx, cy, r):
    return f'<clipPath id="av{key}"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'


# --------------------------------------------------------------------- cards
def hero(t: Theme, w=576, h=464, s=1.0):
    cx, cy, r = w - 86, 92 * s, 58 * s
    body = (
        t.text(28, 118 * s, "Hamad Noor", 44 * s, t.bright, 650)
        + t.text(28, 148 * s, "Backend developer in Dubai", 13 * s, t.muted, 500, mono=True)
        + t.text(28, 238 * s, "I build services,", 27 * s, t.ink, 500)
        + t.text(28, 274 * s, "then explain how they work.", 27 * s, t.ink, 500)
        + f'<path d="M28 {366 * s} H{w - 28}" stroke="{t.stroke}"/>'
        + f'<circle cx="31" cy="{400 * s - 4}" r="3.5" fill="{t.good}"/>'
        + t.text(42, 400 * s, "Open to collaboration", 11.5 * s, t.muted)
        + avatar(t, cx, cy, r)
    )
    svg = t.card(w, h, body)
    return svg.replace("</defs>", avatar_defs(t.key, cx, cy, r) + "</defs>")


def path_card(t: Theme, w=576, h=464):
    nodes = [("client", "HTTP"), ("API", "Go"), ("queue", "async"), ("worker", "retry"), ("Postgres", "SQL")]
    tags = {1: "gator", 3: "gator"}
    nw, ng, x0, ny = 84, 18, 24, 190
    body = t.text(28, 32, "Request path", 11, t.muted)
    body += t.text(28, 108, "Everything after the request.", 22, t.ink, 500)
    for i, (n, sub) in enumerate(nodes):
        x = x0 + i * (nw + ng)
        live = i in (1, 3)
        body += (
            f'<rect x="{x}" y="{ny}" width="{nw}" height="32" rx="8" fill="{t.node_bg}" '
            f'stroke="{t.accent}" stroke-opacity="{0.8 if live else 0.3}"/>'
            + t.text(x + nw / 2, ny + 20.5, n, 11, t.ink if live else t.muted, 500, anchor="middle", mono=True)
            + t.text(x + nw / 2, ny + 54, sub, 9.5, t.muted, 400, anchor="middle", mono=True)
        )
        if i in tags:
            body += t.text(x + nw / 2, ny + 76, tags[i], 8.5, t.accent, 500, anchor="middle", mono=True)
        if i < len(nodes) - 1:
            ax = x + nw + 4
            body += (
                f'<path d="M{ax} {ny + 16} H{ax + 10}" stroke="{t.muted}" stroke-opacity="0.5"/>'
                f'<path d="M{ax + 10} {ny + 16} l-4 -2.4 v4.8 z" fill="{t.muted}" fill-opacity="0.5"/>'
            )
    body += (
        f'<path d="M28 318 H{w - 28}" stroke="{t.stroke}"/>'
        + t.text(28, 352, "go-server-docker and kubernetes-deployment-labs carry it.", 11.5, t.muted)
        + t.text(28, 380, "Queues, retries, and the log when it breaks.", 11.5, t.muted)
    )
    return t.card(w, h, body)


def project_card(t: Theme, name, lines, stack):
    body = (
        t.text(28, 62, name, 16.5, t.ink, 600)
        + "".join(t.text(28, 100 + i * 20, ln, 12.2, t.muted) for i, ln in enumerate(lines))
        + t.text(28, 200, stack, 10, t.accent, 500, mono=True)
    )
    return t.card(CELL_W, CELL_H, body)


def homelab(t: Theme, w=576):
    body = t.text(28, 32, "Homelab", 11, t.muted)
    body += t.text(28, 112, "0 services exposed", 26, t.good, 550)
    body += t.text(28, 146, "Self-hosted and LAN-only.", 12.5, t.muted)
    body += t.text(28, 168, "Where the backend gets tested.", 12.5, t.muted)
    body += f'<path d="M330 40 V192" stroke="{t.stroke}"/>'
    for i, item in enumerate(["Proxmox", "ZFS", "Docker", "Postgres"]):
        body += t.text(356, 68 + i * 34, item, 11.5, t.muted, 400, mono=True)
    return t.card(w, CELL_H, body)


def now_card(t: Theme):
    body = (
        t.text(28, 32, "Now · Dec 2026", 11, t.muted)
        + t.text(28, 82, "Learning", 10, t.muted, 400, mono=True)
        + t.text(28, 110, "Kubernetes", 18, t.ink, 600)
        + t.text(28, 146, "Building", 10, t.muted, 400, mono=True)
        + t.text(28, 174, "Go services", 18, t.ink, 600)
    )
    return t.card(CELL_W, CELL_H, body)


def stack_card(t: Theme):
    items = ["Go", "Python", "Postgres", "Linux", "Docker", "K8s"]
    body = t.text(28, 32, "Stack", 11, t.muted)
    for i, name in enumerate(items):
        col, row = i % 2, i // 2
        body += t.chip(22 + col * 122, 72 + row * 37, 112, name)
    return t.card(CELL_W, CELL_H, body)


def band(t: Theme, w=1152, h=116):
    body = (
        t.text(28, 34, "Working principle", 11, t.muted)
        + t.text(28, 68, "Understand the layer below the one you're working on.", 18, t.ink, 500)
        + t.text(28, 94, "Backend services · Linux · self-hosted.", 11, t.muted)
    )
    return t.card(w, h, body)


# --------------------------------------------------------------------- layouts
def inner(svg: str) -> str:
    return svg[svg.index(">") + 1: svg.rindex("</svg>")]


def compose(t: Theme, cards, pos, w, h):
    groups = "".join(
        f'<g transform="translate({24 + x},{24 + y})">{inner(cards[name])}</g>'
        for name, (x, y) in pos.items()
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-labelledby="title desc">
<title id="title">Hamad Noor — backend developer in Dubai</title>
<desc id="desc">Bento profile: backend developer in Dubai. Selected work: gator, go-server-docker, rag-search-engine, kubernetes-deployment-labs. A self-hosted homelab with no services exposed.</desc>
<rect width="{w}" height="{h}" rx="30" fill="{t.board}"/>
<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="30" stroke="{t.board_stroke}"/>
{groups}
</svg>
'''


def wide_cards(t: Theme):
    return {
        "hero": hero(t),
        "path": path_card(t),
        "p1": project_card(t, "gator",
                           ["An RSS aggregator: fetch feeds,", "store posts, serve them, keep", "the store current."], "Go · Postgres"),
        "p2": project_card(t, "go-server-docker",
                           ["A Go service taken from source", "to a running container: build,", "image, run."], "Go · Docker"),
        "p3": project_card(t, "rag-search-engine",
                           ["Retrieval built by hand, to see", "what the libraries hide: chunk,", "embed, rank."], "Python · Postgres"),
        "p4": project_card(t, "kubernetes-deployment-labs",
                           ["Backend workloads deployed,", "broken, and recovered until", "the manifests hold."], "K8s · YAML"),
        "homelab": homelab(t),
        "now": now_card(t),
        "stack": stack_card(t),
        "band": band(t),
    }


def wide(t: Theme):
    cards = wide_cards(t)
    pos = {
        "hero": (0, 0), "path": (2 * CELL_W, 0),
        "p1": (0, 2 * CELL_H), "p2": (CELL_W, 2 * CELL_H),
        "p3": (2 * CELL_W, 2 * CELL_H), "p4": (3 * CELL_W, 2 * CELL_H),
        "homelab": (0, 3 * CELL_H), "now": (2 * CELL_W, 3 * CELL_H),
        "stack": (3 * CELL_W, 3 * CELL_H), "band": (0, 4 * CELL_H),
    }
    return compose(t, cards, pos, 4 * CELL_W + 48, 4 * CELL_H + CELL_H // 2 + 48)


def narrow(t: Theme):
    cards = {
        "hero": mobile_hero(t),
        "path": mobile_path(t),
        "p1": wide_cards(t)["p1"], "p2": wide_cards(t)["p2"],
        "p3": wide_cards(t)["p3"], "p4": wide_cards(t)["p4"],
        "homelab": mobile_homelab(t),
        "stack": stack_card(t),
        "band": mobile_band(t),
    }
    order = ["hero", "path", "p1", "p2", "p3", "p4", "homelab", "stack", "band"]
    pos, y = {}, 0
    for name in order:
        svg = cards[name]
        h = int(svg.split('height="', 1)[1].split('"', 1)[0])
        pos[name] = (0, y)
        y += h
    return compose(t, cards, pos, CELL_W + 48, y + 48)


def mobile_hero(t: Theme):
    cx, cy, r = 44, 56, 34
    body = (
        t.text(92, 50, "Hamad Noor", 26, t.bright, 650)
        + t.text(92, 72, "Backend developer in Dubai", 9.8, t.muted, 500, mono=True)
        + t.text(24, 156, "I build services, then", 19, t.ink, 500)
        + t.text(24, 182, "explain how they work.", 19, t.ink, 500)
        + f'<path d="M24 222 H{CELL_W - 24}" stroke="{t.stroke}"/>'
        + f'<circle cx="27" cy="248" r="3.2" fill="{t.good}"/>'
        + t.text(37, 252, "Open to collaboration", 10.5, t.muted)
        + avatar(t, cx, cy, r)
    )
    svg = t.card(CELL_W, 272, body)
    return svg.replace("</defs>", avatar_defs(t.key, cx, cy, r) + "</defs>")


def mobile_path(t: Theme):
    nodes = [("client", "HTTP"), ("API", "Go"), ("queue", "async"), ("worker", "retry"), ("Postgres", "SQL")]
    h = 424
    body = t.text(28, 32, "Request path", 11, t.muted)
    body += t.text(24, 84, "Everything after", 19, t.ink, 500)
    body += t.text(24, 108, "the request.", 19, t.ink, 500)
    ny = 136
    for i, (n, sub) in enumerate(nodes):
        y = ny + i * 50
        body += (
            f'<rect x="24" y="{y}" width="112" height="30" rx="8" fill="{t.node_bg}" stroke="{t.accent}" stroke-opacity="0.55"/>'
            + t.text(80, y + 19.5, n, 10.5, t.ink, 500, anchor="middle", mono=True)
            + t.text(148, y + 19.5, sub, 9.5, t.muted, 400, mono=True)
        )
        if i < len(nodes) - 1:
            body += f'<path d="M80 {y + 32} v12" stroke="{t.muted}" stroke-opacity="0.4"/>'
    body += t.text(24, 396, "go-server-docker · kubernetes-deployment-labs", 9.5, t.muted, 400, mono=True)
    return t.card(CELL_W, h, body)


def mobile_homelab(t: Theme):
    body = (
        t.text(28, 32, "Homelab", 11, t.muted)
        + t.text(24, 78, "0 services", 20, t.good, 550)
        + t.text(24, 102, "exposed", 20, t.good, 550)
        + t.text(24, 136, "Proxmox, ZFS, Docker,", 11.5, t.muted)
        + t.text(24, 154, "Postgres. LAN-only,", 11.5, t.muted)
        + t.text(24, 172, "where the backend gets", 11.5, t.muted)
        + t.text(24, 190, "tested.", 11.5, t.muted)
    )
    return t.card(CELL_W, CELL_H, body)


def mobile_band(t: Theme):
    body = (
        t.text(24, 44, "Working principle", 11, t.muted)
        + t.text(24, 84, "Understand the layer", 18, t.ink, 500)
        + t.text(24, 108, "below the one you're", 18, t.ink, 500)
        + t.text(24, 132, "working on.", 18, t.ink, 500)
        + t.text(24, 172, "Backend services · Linux", 10.5, t.muted)
        + t.text(24, 188, "self-hosted · Dubai", 10.5, t.muted)
    )
    return t.card(CELL_W, CELL_H, body)


dark = Theme(DARK, "d")
light = Theme(LIGHT, "l")

(OUT / "bento.svg").write_text(wide(dark), encoding="utf-8")
(OUT / "bento-light.svg").write_text(wide(light), encoding="utf-8")
(OUT / "bento-mobile.svg").write_text(narrow(dark), encoding="utf-8")
(OUT / "bento-mobile-light.svg").write_text(narrow(light), encoding="utf-8")

PREFIX = "bento/" if OUT.name == "bento" else ""
ALT = ("Hamad Noor — backend developer in Dubai. Selected work: gator, go-server-docker, "
       "rag-search-engine, kubernetes-deployment-labs. A self-hosted homelab with no services exposed.")
readme = f'''<div align="center">

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="{PREFIX}bento-mobile.svg">
  <source media="(max-width: 600px)" srcset="{PREFIX}bento-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="{PREFIX}bento.svg">
  <img src="{PREFIX}bento-light.svg" width="100%" alt="{html.escape(ALT, quote=True)}">
</picture>

<br>

<sub><b>Selected work</b> — <a href="https://github.com/Hamadn/gator">gator</a> · <a href="https://github.com/Hamadn/go-server-docker">go-server-docker</a> · <a href="https://github.com/Hamadn/rag-search-engine">rag-search-engine</a> · <a href="https://github.com/Hamadn/kubernetes-deployment-labs">kubernetes-deployment-labs</a></sub>

<br><br>

<sub>Dubai — <a href="mailto:&#110;&#104;&#97;&#109;&#97;&#100;&#57;&#49;&#57;&#64;&#103;&#109;&#97;&#105;&#108;&#46;&#99;&#111;&#109;">email</a> · <a href="https://linkedin.com/in/hn04">LinkedIn</a></sub>

</div>
'''
README_PATH = (OUT.parent / "README.md") if OUT.name == "bento" else (OUT / "README.bento.md")
README_PATH.write_text(readme, encoding="utf-8")

for f in ["bento.svg", "bento-light.svg", "bento-mobile.svg", "bento-mobile-light.svg"]:
    print(f, (OUT / f).stat().st_size, "bytes")
print("readme:", README_PATH.stat().st_size, "bytes →", README_PATH)
