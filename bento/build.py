#!/usr/bin/env python3
"""Generate the bento profile board (dark + light) and the README.

Usage:
    python3 bento/build.py            # rewrite bento/*.svg and README.md
    WRITE_CARDS=1 python3 bento/build.py   # also dump individual cards

The avatar is embedded as a data URI so each board stays a single file.
"""
from __future__ import annotations

import base64
import html
import os
import urllib.request
from pathlib import Path

OUT = Path(__file__).parent
CELL_W, CELL_H, PAD = 288, 232, 6
RX = 20

GITHUB_STACK = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace"

DARK = dict(
    bg_top="#171b28", bg_bot="#11141d", stroke="#252b3d",
    ink="#d7e0ff", bright="#e8efff", muted="#8591b5", dim="#4d5878",
    chip_bg="#1e2436", node_bg="#1b2133",
    blue="#82aaff", purple="#c099ff", green="#c3e88d", orange="#ff966c", cyan="#86e1fc",
    board="#0d1117", board_stroke="#1b2130", glow=0.055,
)
LIGHT = dict(
    bg_top="#ffffff", bg_bot="#f3f6fc", stroke="#e2e8f4",
    ink="#26304a", bright="#0f172a", muted="#5c6784", dim="#9aa4bd",
    chip_bg="#eef2fa", node_bg="#eef2fa",
    blue="#2f6fe4", purple="#8152e8", green="#3f8f22", orange="#d9601f", cyan="#0d87a8",
    board="#f7f9fd", board_stroke="#e4e9f3", glow=0.05,
)

POS = {
    "hero": (0, 0),
    "about": (2 * CELL_W, 0),
    "now": (2 * CELL_W, CELL_H),
    "stats": (3 * CELL_W, CELL_H),
    "p1": (0, 2 * CELL_H),
    "p2": (CELL_W, 2 * CELL_H),
    "homelab": (2 * CELL_W, 2 * CELL_H),
    "stack": (3 * CELL_W, 2 * CELL_H),
    "p3": (0, 3 * CELL_H),
    "p4": (CELL_W, 3 * CELL_H),
    "flow": (2 * CELL_W, 3 * CELL_H),
    "band": (0, 4 * CELL_H),
}
M = 24
BOARD_W = 4 * CELL_W + 2 * M
BOARD_H = 4 * CELL_H + CELL_H // 2 + 2 * M


def esc(s: str) -> str:
    return html.escape(s, quote=True)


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
            f'letter-spacing="{ls}" opacity="{opacity}">{esc(s)}</text>'
        )

    def chip(self, x, y, w, label, accent, h=27, size=11):
        return (
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{self.chip_bg}" stroke="{self.stroke}"/>'
            f'<circle cx="{x + 12}" cy="{y + h / 2}" r="2.5" fill="{accent}"/>'
            + self.text(x + 21, y + h / 2 + 3.8, label, size, self.ink, 450)
        )

    def card(self, cols, rows, accent, label, body, extra_defs=""):
        self.uid += 1
        uid = self.uid
        w, h = CELL_W * cols, int(CELL_H * rows)
        x, y = PAD, PAD
        cw, ch = w - 2 * PAD, h - 2 * PAD
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img">
<defs>
  <linearGradient id="bg{uid}{self.key}" x1="0" y1="0" x2="0.35" y2="1">
    <stop offset="0" stop-color="{self.bg_top}"/>
    <stop offset="1" stop-color="{self.bg_bot}"/>
  </linearGradient>
  <clipPath id="clip{uid}{self.key}"><rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="{RX}"/></clipPath>
  {extra_defs}
</defs>
<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="{RX}" fill="url(#bg{uid}{self.key})"/>
<g clip-path="url(#clip{uid}{self.key})">
  <circle cx="{w - 42}" cy="{y + 18}" r="86" fill="{accent}" opacity="{self.glow}"/>
</g>
<rect x="{x + 0.5}" y="{y + 0.5}" width="{cw - 1}" height="{ch - 1}" rx="{RX}" stroke="{self.stroke}"/>
<circle cx="{x + 22}" cy="{y + 27}" r="3" fill="{accent}"/>
{self.text(x + 33, y + 31, label.upper(), 10.2, accent, 500, mono=True, ls=1.5)}
{body}
</svg>
'''


def avatar_bytes() -> bytes:
    """Use a local avatar.png, downloading the GitHub avatar once if missing."""
    path = OUT / "avatar.png"
    if not path.exists():
        urllib.request.urlretrieve("https://github.com/Hamadn.png?size=320", path)
    return path.read_bytes()


def build_cards(t: Theme):
    """Return {name: svg} for one theme."""
    cards = {}
    HW, HH = CELL_W * 2, CELL_H * 2

    # ------------------------------------------------------------ hero (2x2)
    avatar = base64.b64encode(avatar_bytes()).decode()
    av_cx, av_cy, av_r = HW - 74, 92, 60
    hero_defs = (
        f'<linearGradient id="hl{t.key}" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{t.blue}"/><stop offset="1" stop-color="{t.purple}"/></linearGradient>'
        f'<clipPath id="av{t.key}"><circle cx="{av_cx}" cy="{av_cy}" r="{av_r}"/></clipPath>'
    )
    hero_body = (
        t.text(28, 108, "Hamad Noor", 44, t.bright, 650)
        + t.text(28, 138, "Backend developer", 13.5, t.muted, 500, mono=True, ls=0.4)
        + t.text(28, 220, "I build services,", 27, f"url(#hl{t.key})", 500)
        + t.text(28, 256, "then explain how they work.", 27, f"url(#hl{t.key})", 500)
        + t.text(28, 300, "APIs, queues, Postgres — Go and Python on Linux.", 12.3, t.muted)
        + f'<path d="M28 366 H{HW - 28}" stroke="{t.stroke}"/>'
        + f'<circle cx="31" cy="400" r="4" fill="{t.green}"/>'
        + t.text(43, 404, "open to collaboration", 11.5, t.muted)
        + t.text(HW - 28, 404, "Go · Python · Linux · K8s", 11, t.dim, 500, anchor="end", mono=True)
        + f'<image href="data:image/jpeg;base64,{avatar}" x="{av_cx - av_r}" y="{av_cy - av_r}" '
          f'width="{2 * av_r}" height="{2 * av_r}" clip-path="url(#av{t.key})" preserveAspectRatio="xMidYMid slice"/>'
        + f'<circle cx="{av_cx}" cy="{av_cy}" r="{av_r}" fill="none" stroke="{t.stroke}" stroke-width="1.5"/>'
    )
    cards["hero"] = t.card(2, 2, t.blue, "backend / dubai / 2026", hero_body, hero_defs)

    # ------------------------------------------------------------ about (2x1)
    cards["about"] = t.card(2, 1, t.purple, "about",
        t.text(28, 88, "Backend developer in Dubai. I care about", 14, t.ink)
        + t.text(28, 112, "APIs, data, queues and the logs when", 14, t.ink)
        + t.text(28, 136, "they break. Currently: Kubernetes.", 14, t.ink)
        + t.text(28, 196, "frontend roots · backend focus", 10, t.purple, 500, mono=True, ls=0.7)
    )

    # ------------------------------------------------------------ now (1x1)
    cards["now"] = t.card(1, 1, t.orange, "now / dec 2026",
        t.text(24, 78, "LEARNING", 9.5, t.dim, 500, mono=True, ls=1.1)
        + t.text(24, 104, "Kubernetes", 20, t.ink, 600)
        + t.text(24, 140, "BUILDING", 9.5, t.dim, 500, mono=True, ls=1.1)
        + t.text(24, 166, "Go services", 20, t.ink, 600)
        + t.text(24, 200, "automation, daily", 10.5, t.orange, 500, mono=True)
    )

    # ------------------------------------------------------------ stats (1x1)
    spark = "M24 176 L52 166 L80 170 L108 150 L136 158 L164 142 L192 148 L220 132 L248 138"
    cards["stats"] = t.card(1, 1, t.green, "github / last year",
        t.text(24, 102, "134", 46, t.ink, 650)
        + t.text(26, 124, "commits", 11, t.muted, 500, mono=True)
        + f'<path d="{spark}" stroke="{t.green}" stroke-width="1.6" opacity="0.75"/>'
        + f'<circle cx="248" cy="138" r="2.6" fill="{t.green}"/>'
        + t.text(24, 202, "38 repos · 81 PRs", 10, t.dim, 500, mono=True)
    )

    # ------------------------------------------------------------ projects (1x1)
    projects = [
        ("gator", ["Go RSS aggregator: HTTP", "handlers, SQL and", "background workers."], "Go · Postgres", t.blue),
        ("go-server-docker", ["A Go service packaged", "and run end to end", "with Docker."], "Go · Docker", t.green),
        ("rag-search-engine", ["Retrieval service built", "to understand retrieval,", "not just call an API."], "Python · RAG", t.purple),
        ("kubernetes-labs", ["Deploying, breaking and", "recovering backend", "workloads on Kubernetes."], "K8s · YAML", t.cyan),
    ]
    for i, (name, lines, stack, accent) in enumerate(projects, 1):
        body = (
            t.text(28, 82, name, 16, t.ink, 600)
            + "".join(t.text(28, 112 + j * 19, ln, 12.2, t.muted) for j, ln in enumerate(lines))
            + t.text(28, 196, stack, 10, accent, 500, mono=True, ls=0.6)
        )
        cards[f"p{i}"] = t.card(1, 1, accent, f"{i:02d} / project", body)

    # ------------------------------------------------------------ homelab (1x1)
    leds = ""
    for i in range(12):
        for j in range(3):
            on = (i + j) % 3 != 2
            col = [t.green, t.cyan, t.purple][(i + j) % 3] if on else t.dim
            leds += (f'<circle cx="{26 + i * 20}" cy="{192 + j * 13}" r="2.2" '
                     f'fill="{col}" opacity="{0.85 if on else 0.3}"/>')
    cards["homelab"] = t.card(1, 1, t.green, "homelab / sandbox",
        t.text(24, 78, "Proxmox · ZFS · Docker", 13, t.ink, 500)
        + t.text(24, 100, "Postgres · self-hosted", 13, t.ink, 500)
        + t.text(24, 140, "0 services exposed", 13.5, t.green, 600)
        + t.text(24, 162, "where the backend gets tested", 10.5, t.muted)
        + leds
    )

    # ------------------------------------------------------------ stack (1x1)
    stack_items = [("Go", t.blue), ("Python", t.green), ("Postgres", t.purple),
                   ("Linux", t.cyan), ("Docker", t.blue), ("K8s", t.orange)]
    stack_body = ""
    for i, (name, accent) in enumerate(stack_items):
        col, row = i % 2, i // 2
        stack_body += t.chip(22 + col * 115, 72 + row * 37, 108, name, accent, h=27, size=11.5)
    stack_body += t.text(24, 202, "daily drivers", 9.5, t.dim, 500, mono=True, ls=0.8)
    cards["stack"] = t.card(1, 1, t.purple, "stack / backend", stack_body)

    # ------------------------------------------------------------ flow (2x1)
    nodes = ["client", "API", "queue", "worker", "Postgres"]
    subs = ["HTTP", "Go", "async", "retry", "SQL"]
    nw, ng, nx, ny = 84, 18, 24, 79
    flow_body = ""
    for i, (n, s) in enumerate(zip(nodes, subs)):
        x = nx + i * (nw + ng)
        active = i in (1, 3)
        accent = t.blue if active else t.dim
        flow_body += (
            f'<rect x="{x}" y="{ny}" width="{nw}" height="30" rx="8" fill="{t.node_bg}" '
            f'stroke="{accent}" stroke-opacity="{0.75 if active else 0.35}"/>'
            + t.text(x + nw / 2, ny + 19.5, n, 10.5, t.ink if active else t.muted, 500, anchor="middle", mono=True)
            + t.text(x + nw / 2, ny + 53, s, 9, t.dim, 400, anchor="middle", mono=True)
        )
        if i < len(nodes) - 1:
            ax = x + nw + 4
            flow_body += (
                f'<path d="M{ax} {ny + 15} H{ax + 10}" stroke="{t.dim}" stroke-width="1.2"/>'
                f'<path d="M{ax + 10} {ny + 15} l-4 -2.4 v4.8 z" fill="{t.dim}"/>'
            )
    cards["flow"] = t.card(2, 1, t.cyan, "backend / request path",
        flow_body + t.text(28, 190, "The part I like: everything after the request.", 12, t.muted)
    )

    # ------------------------------------------------------------ band (4x0.5)
    cards["band"] = t.card(4, 0.5, t.orange, "working principle / 2026",
        t.text(28, 58, "Understand the layer below the one you're working on.", 18, t.ink, 500)
        + t.text(28, 88, "Backend services · Linux · self-hosted · Dubai — open to collaboration.", 11, t.muted)
    )
    return cards


def inner(svg: str) -> str:
    return svg[svg.index(">") + 1: svg.rindex("</svg>")]


def compose(cards, t: Theme) -> str:
    groups = []
    for name, (x, y) in POS.items():
        groups.append(f'<g transform="translate({M + x},{M + y})">{inner(cards[name])}</g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{BOARD_W}" height="{BOARD_H}" viewBox="0 0 {BOARD_W} {BOARD_H}" fill="none" role="img" aria-labelledby="title desc">
<title id="title">Hamad Noor — backend developer in Dubai</title>
<desc id="desc">Bento profile: backend developer in Dubai. Go, Python, Linux, Kubernetes. Selected work: gator, go-server-docker, rag-search-engine, kubernetes-deployment-labs. Homelab sandbox with no exposed services.</desc>
<rect width="{BOARD_W}" height="{BOARD_H}" rx="30" fill="{t.board}"/>
<rect x="0.5" y="0.5" width="{BOARD_W - 1}" height="{BOARD_H - 1}" rx="30" stroke="{t.board_stroke}"/>
{''.join(groups)}
</svg>
'''


def write_card_files(cards, dirname: str):
    d = OUT / dirname
    d.mkdir(exist_ok=True)
    for name, svg in cards.items():
        (d / f"{name}.svg").write_text(svg, encoding="utf-8")


dark = Theme(DARK, "d")
light = Theme(LIGHT, "l")
dark_cards = build_cards(dark)
light_cards = build_cards(light)
if os.environ.get("WRITE_CARDS"):
    write_card_files(dark_cards, "cards")
    write_card_files(light_cards, "cards-light")

(OUT / "bento.svg").write_text(compose(dark_cards, dark), encoding="utf-8")
(OUT / "bento-light.svg").write_text(compose(light_cards, light), encoding="utf-8")

# The README lives at the repo root, so image paths are relative to it.
PREFIX = "bento/" if OUT.name == "bento" else ""

ALT = ("Hamad Noor — backend developer in Dubai. Go, Python, Linux, Kubernetes. "
       "Selected work: gator, go-server-docker, rag-search-engine, kubernetes-deployment-labs. "
       "Homelab sandbox with no exposed services.")
readme = f'''<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{PREFIX}bento.svg">
  <source media="(prefers-color-scheme: light)" srcset="{PREFIX}bento-light.svg">
  <img src="{PREFIX}bento.svg" width="100%" alt="{esc(ALT)}">
</picture>

<br>

<sub><b>Selected work</b> — <a href="https://github.com/Hamadn/gator">gator</a> · <a href="https://github.com/Hamadn/go-server-docker">go-server-docker</a> · <a href="https://github.com/Hamadn/rag-search-engine">rag-search-engine</a> · <a href="https://github.com/Hamadn/kubernetes-deployment-labs">kubernetes-labs</a></sub>

<br><br>

<sub>Dubai — <a href="mailto:&#110;&#104;&#97;&#109;&#97;&#100;&#57;&#49;&#57;&#64;&#103;&#109;&#97;&#105;&#108;&#46;&#99;&#111;&#109;">email</a> · <a href="https://linkedin.com/in/hn04">LinkedIn</a></sub>

</div>
'''
README_PATH = (OUT.parent / "README.md") if OUT.name == "bento" else (OUT / "README.bento.md")
README_PATH.write_text(readme, encoding="utf-8")

preview = f'''<!doctype html>
<html><head><meta charset="utf-8"><title>Bento preview</title>
<style>
  body {{ margin:0; background:#0d1117; color:#c9d1d9; font-family:{GITHUB_STACK}; }}
  .wrap {{ max-width: 880px; margin:0 auto; padding:32px 24px 64px; }}
  .label {{ font: 600 11px {MONO}; letter-spacing:.14em; color:#6e7681; margin:0 0 12px; text-transform:uppercase; }}
  img {{ display:block; width:100%; }}
  .light {{ background:#fff; }}
</style></head>
<body><div class="wrap">
<p class="label">dark</p>
<img src="bento.svg" alt="">
</div>
<div class="wrap light">
<p class="label">light</p>
<img src="bento-light.svg" alt="">
</div></body></html>'''
if os.environ.get("PREVIEW"):
    (OUT / "preview.html").write_text(preview, encoding="utf-8")

print("dark board:", (OUT / "bento.svg").stat().st_size, "bytes")
print("light board:", (OUT / "bento-light.svg").stat().st_size, "bytes")
print("readme:", README_PATH.stat().st_size, "bytes →", README_PATH)
