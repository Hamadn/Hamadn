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
SKETCH_FONT = "'Brush Script MT','Segoe Script','Bradley Hand','Comic Sans MS',cursive"


def sketch(x, y, w, h, r):
    """Rounded rectangle as a wobbly hand-drawn path (sketch look)."""
    def ctrl(p0, p1, n, j):
        mx = (p0[0] + p1[0]) / 2 + n[0] * 0.4142 * r
        my = (p0[1] + p1[1]) / 2 + n[1] * 0.4142 * r
        return (mx + j[0], my + j[1])
    corners = [
        ((x + w - r, y), (x + w, y + r), (0.7071, -0.7071), (1.6, -1.2)),
        ((x + w, y + h - r), (x + w - r, y + h), (0.7071, 0.7071), (-1.2, 1.8)),
        ((x + r, y + h), (x, y + h - r), (-0.7071, 0.7071), (-1.4, -1.0)),
        ((x, y + r), (x + r, y), (-0.7071, -0.7071), (1.0, 1.5)),
    ]
    c0 = ctrl(*corners[0]); c1 = ctrl(*corners[1])
    c2 = ctrl(*corners[2]); c3 = ctrl(*corners[3])
    d = f"M {x + r} {y}"
    d += f" H {x + w - r}"
    d += f" Q {c0[0]:.2f} {c0[1]:.2f} {x + w} {y + r}"
    d += f" V {y + h - r}"
    d += f" Q {c1[0]:.2f} {c1[1]:.2f} {x + w - r} {y + h}"
    d += f" H {x + r}"
    d += f" Q {c2[0]:.2f} {c2[1]:.2f} {x} {y + h - r}"
    d += f" V {y + r}"
    d += f" Q {c3[0]:.2f} {c3[1]:.2f} {x + r} {y} Z"
    return d

DARK = dict(
    stroke="#ffffff",
    ink="#ffffff", bright="#ffffff", muted="#a39a88",
    accent="#ffffff", good="#c3e88d",
)
LIGHT = dict(
    stroke="#e2e8f4",
    ink="#000000", bright="#0f172a", muted="#5c6784",
    accent="#2456c9", good="#2f7d1c",
)


class Theme:
    def __init__(self, d, key):
        self.__dict__.update(d)
        self.key = key
        self.uid = 0

    def text(self, x, y, s, size=12, fill=None, weight=400, anchor="start",
             mono=False, ls=0, opacity=1.0):
        fam = MONO if mono else SKETCH_FONT
        fill = "#ffffff" if self.key == "d" else "#000000"  # font: white on dark, black on light
        return (
            f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" '
            f'letter-spacing="{ls}" opacity="{opacity}">{html.escape(s, quote=True)}</text>'
        )

    def chip(self, x, y, w, label, h=27, size=11):
        return (
            f'<path d="{sketch(x, y, w, h, 8)}" fill="none" stroke="{self.stroke}"/>'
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
  <clipPath id="clip{uid}{self.key}"><rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="{RX}"/></clipPath>
</defs>
<path d="{sketch(x, y, cw, ch, RX)}" fill="none" stroke="{self.stroke}"/>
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


BANNER = OUT / "banner.jpg"
if not BANNER.exists():
    BANNER.write_bytes(Path("/home/hamad/Downloads/banner.jpg").read_bytes())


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
        + t.text(28, 400 * s, "Open to collaboration", 11.5 * s, t.muted)
        + avatar(t, cx, cy, r)
    )
    svg = t.card(w, h, body)
    return svg.replace("</defs>", avatar_defs(t.key, cx, cy, r) + "</defs>")


def bootdev_card(t: Theme, w=576, h=464):
    src = OUT / "bootdev.png"
    if not src.exists():
        urllib.request.urlretrieve("https://api.boot.dev/v1/users/public/d4d672a7-77ca-4d3c-ad0b-ab4c6555f343/thumbnail", src)
    b64 = base64.b64encode(src.read_bytes()).decode()
    iw, ih = 640, 360
    scale = min((w - 12) / iw, (h - 12) / ih)
    iw2, ih2 = iw * scale, ih * scale
    x = 6 + (w - 12 - iw2) / 2
    y = 6 + (h - 12 - ih2) / 2
    body = (
        f'<image href="data:image/jpeg;base64,{b64}" x="{x}" y="{y}" width="{iw2}" height="{ih2}" preserveAspectRatio="xMidYMid meet"/>'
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
<rect width="{w}" height="{h}" fill="none"/>
{groups}
</svg>
'''


def wide_cards(t: Theme):
    return {
        "hero": hero(t),
        "bootdev": bootdev_card(t),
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
        "hero": (0, 0), "bootdev": (2 * CELL_W, 0),
        "p1": (0, 2 * CELL_H), "p2": (CELL_W, 2 * CELL_H),
        "p3": (2 * CELL_W, 2 * CELL_H), "p4": (3 * CELL_W, 2 * CELL_H),
        "homelab": (0, 3 * CELL_H), "now": (2 * CELL_W, 3 * CELL_H),
        "stack": (3 * CELL_W, 3 * CELL_H), "band": (0, 4 * CELL_H),
    }
    bottom = max(y + int(cards[n].split('height="', 1)[1].split('"', 1)[0]) for n, (x, y) in pos.items())
    return compose(t, cards, pos, 4 * CELL_W + 48, bottom + 24)


def narrow(t: Theme):
    cards = {
        "hero": mobile_hero(t),
        "bootdev": bootdev_card(t, CELL_W, 232),
        "p1": wide_cards(t)["p1"], "p2": wide_cards(t)["p2"],
        "p3": wide_cards(t)["p3"], "p4": wide_cards(t)["p4"],
        "homelab": mobile_homelab(t),
        "stack": stack_card(t),
        "band": mobile_band(t),
    }
    order = ["hero", "bootdev", "p1", "p2", "p3", "p4", "homelab", "stack", "band"]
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
        + t.text(24, 252, "Open to collaboration", 10.5, t.muted)
        + avatar(t, cx, cy, r)
    )
    svg = t.card(CELL_W, 272, body)
    return svg.replace("</defs>", avatar_defs(t.key, cx, cy, r) + "</defs>")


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
readme = f'''<p align="center">
  <img src="bento/banner.jpg" alt="Hamad Noor — banner" width="800">
</p>

<br>

<div align="center">

**Full-stack, backend-focused engineer in Dubai building reliable Go and Python services, using AI with notes to engineer.**

<a href="mailto:&#110;&#104;&#97;&#109;&#97;&#100;&#57;&#49;&#57;&#64;&#103;&#109;&#97;&#105;&#108;&#46;&#99;&#111;&#109;">email</a> · <a href="https://linkedin.com/in/hn04">LinkedIn</a> · <a href="https://github.com/Hamadn">GitHub</a>

</div>

<br>

<p align="center">
  <img src="https://angusu.de/icon-marquee/api/Hamadn/Hamadn.svg?include=go,python,linux,docker,kubernetes,postgresql,opencode&name=Hamad&height=56&gap=14&width=760&speed=40&edgeFade=24" alt="Hamad's tech stack marquee" width="760">
</p>

<br>

<div align="center">

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="{PREFIX}bento-mobile.svg">
  <source media="(max-width: 600px)" srcset="{PREFIX}bento-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="{PREFIX}bento.svg">
  <img src="{PREFIX}bento-light.svg" width="100%" alt="{html.escape(ALT, quote=True)}">
</picture>

</div>

<br>

## Selected work

- **[gator](https://github.com/Hamadn/gator)** — RSS aggregator: fetch feeds, store posts, serve them, keep the store current. `Go · Postgres`
- **[go-server-docker](https://github.com/Hamadn/go-server-docker)** — Go service from source to a running container: build, image, run. `Go · Docker`
- **[rag-search-engine](https://github.com/Hamadn/rag-search-engine)** — retrieval built by hand: chunk, embed, rank. `Python · Postgres`
- **[kubernetes-deployment-labs](https://github.com/Hamadn/kubernetes-deployment-labs)** — backend workloads deployed, broken, and recovered until the manifests hold. `K8s · YAML`

<br>

## Boot.dev

**16 courses completed · 6 projects completed** on [Boot.dev](https://www.boot.dev/u/hamadnoor)

<details>
<summary><b>Show completed courses &amp; projects (16 + 6)</b></summary>

<br>

### Completed courses

| Course | Completed | Certificate |
| --- | --- | --- |
| Learn Web Security in Go | Dec 2, 2026 | [View certificate](https://www.boot.dev/certificates/144c3f01-ca93-4623-bc4e-ed8b9ad68e3e) |
| Learn Kubernetes | Nov 6, 2026 | [View certificate](https://www.boot.dev/certificates/9c8a28d8-39f4-43a5-aa2f-ca2cb909a404) |
| Learn AI Coding | Nov 2, 2026 | [View certificate](https://www.boot.dev/certificates/b519bd63-741b-40e2-aae2-9e2e8cb24322) |
| Learn File Servers and CDNs with S3 and CloudFront | Oct 15, 2026 | [View certificate](https://www.boot.dev/certificates/dd66b9a5-5c06-4aff-be08-c1e87a92b61a) |
| Learn Pub/Sub in RabbitMQ and Go | Oct 1, 2026 | [View certificate](https://www.boot.dev/certificates/de601581-30f0-4360-bac0-a11d3f1dd529) |
| Learn SQL | Jul 7, 2026 | [View certificate](https://www.boot.dev/certificates/e45c2804-3374-4d29-aaef-5d9fb15d2155) |
| Learn HTTP Clients in Go | Jun 27, 2026 | [View certificate](https://www.boot.dev/certificates/e5d7108f-4c82-4b89-b8bc-9a2b51b3cbb8) |
| Learn Go | Jun 24, 2026 | [View certificate](https://www.boot.dev/certificates/a9787911-d74e-4fe2-8fbf-336dec6e4f26) |
| Learn Docker | Jun 6, 2026 | [View certificate](https://www.boot.dev/certificates/4b1149b8-0c34-4a8e-8849-6d35db8216e2) |
| Learn Memory Management in C | May 23, 2026 | [View certificate](https://www.boot.dev/certificates/92e7ef43-7f18-424d-ad7e-454189a8050e) |
| Learn Git 2 | Feb 2, 2026 | [View certificate](https://www.boot.dev/certificates/83f604a0-b965-4ef3-bda2-1c3456f0a69a) |
| Learn Functional Programming in Python | Jan 18, 2026 | [View certificate](https://www.boot.dev/certificates/a3f4e8d0-808f-469b-9087-0018028e7cd9) |
| Learn Object Oriented Programming in Python | Jan 5, 2026 | [View certificate](https://www.boot.dev/certificates/269bcb24-88b1-4901-9ad7-ea512338caa6) |
| Learn Git | Jan 1, 2026 | [View certificate](https://www.boot.dev/certificates/b794efb3-04be-45ea-a2c7-dafda8dabcf7) |
| Learn Python for Beginners | Dec 29, 2025 | [View certificate](https://www.boot.dev/certificates/7d050380-12fc-4153-8a7a-6dbc9c348ddf) |
| Learn Linux | Dec 20, 2025 | [View certificate](https://www.boot.dev/certificates/664bbdcb-ce90-4635-982a-bc5d66e72df9) |

### Completed projects

| Project | Completed | Repository | Certificate |
| --- | --- | --- | --- |
| Build a Blog Aggregator in Go | Jul 16, 2026 | [gator](https://github.com/Hamadn/gator) | [View certificate](https://www.boot.dev/certificates/c3bb4515-91ba-49b7-be64-1fb2f9f834e9) |
| Build a Pokedex in Go | Jul 8, 2026 | [pokedexcli](https://github.com/Hamadn/pokedexcli) | [View certificate](https://www.boot.dev/certificates/0f9ee07f-fc14-4e47-b65a-7bbf66371e2a) |
| Build a Static Site Generator in Python | Jun 4, 2026 | [static-site-generator](https://github.com/Hamadn/static-site-generator) | [View certificate](https://www.boot.dev/certificates/c09c113e-b012-4f84-958f-48c4a7b85bc0) |
| Build an AI Agent in Python | Jan 28, 2026 | [ai-agent](https://github.com/Hamadn/ai-agent) | [View certificate](https://www.boot.dev/certificates/a80b900f-caf4-4a3a-bf38-53d13dee7d6f) |
| Build Asteroids using Python and Pygame | Jan 8, 2026 | [asteroids_pygame](https://github.com/Hamadn/asteroids_pygame) | [View certificate](https://www.boot.dev/certificates/739d4d64-38d1-411d-a665-5b3bc1b5a37a) |
| Build a BookBot in Python | Jan 2, 2026 | [bookbot](https://github.com/Hamadn/bookbot) | [View certificate](https://www.boot.dev/certificates/1d2b42cb-4720-4c8f-adc2-4ffdbc1c7c98) |

</details>

<br>

## GitHub stats

<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="profile/stats-dark.svg"><img src="profile/stats.svg" alt="GitHub stats" width="49%"></picture>
  <picture><source media="(prefers-color-scheme: dark)" srcset="profile/top-langs-dark.svg"><img src="profile/top-langs.svg" alt="Top languages" width="49%"></picture>
</p>
<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="profile/streak-dark.svg"><img src="profile/streak.svg" alt="GitHub streak" width="60%"></picture>
</p>
'''
README_PATH = (OUT.parent / "README.md") if OUT.name == "bento" else (OUT / "README.bento.md")
README_PATH.write_text(readme, encoding="utf-8")

for f in ["bento.svg", "bento-light.svg", "bento-mobile.svg", "bento-mobile-light.svg"]:
    print(f, (OUT / f).stat().st_size, "bytes")
print("readme:", README_PATH.stat().st_size, "bytes →", README_PATH)
