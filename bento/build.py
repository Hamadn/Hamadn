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
import collections
import datetime
import html
import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path

OUT = Path(__file__).parent
PAD = 6
RX = 20
CELL_W, CELL_H = 288, 232
GUT = 24  # visible gap between neighbouring card strokes
PAD_T = 32  # inset between a card stroke and the text inside it


def W(n: int) -> int:
    """Width of a card spanning n columns, including inner gutters."""
    return n * CELL_W + (n - 1) * GUT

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
    stroke="#000000",
    ink="#000000", bright="#0f172a", muted="#46536e",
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


# --------------------------------------------------------------------- stats
STATS_PATH = OUT / "stats.json"
STATS_FALLBACK = {
    "commits": 177, "prs": 81, "issues": 2, "active_days": 47,
    "contributions": 207, "weeks": [],
    "languages": [["Python", 13], ["JavaScript", 4], ["Shell", 3], ["Go", 3], ["Lua", 1]],
    "language_total": 27, "stars": 0, "contributed": 1,
    "current_streak": 0, "longest_streak": 0,
    "as_of": "2026-12",
}


def _token():
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        return tok
    try:
        out = subprocess.run(["gh", "auth", "token"], capture_output=True,
                             text=True, timeout=10).stdout.strip()
        return out or None
    except Exception:
        return None


def _api(path, token, payload=None):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        data=json.dumps(payload).encode() if payload else None,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "bento-build",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)


def _fetch(login="Hamadn"):
    """Live numbers: commits, calendar, PRs/issues and language spread."""
    token = _token()
    if not token:
        raise RuntimeError("no GitHub token")
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          totalCommitContributions
          contributionCalendar {
            totalContributions
            weeks { contributionDays { contributionCount } }
          }
        }
        repositoriesContributedTo(first: 1) { totalCount }
      }
    }"""
    data = _api("/graphql", token, {"query": query, "variables": {"login": login}})
    coll = data["data"]["user"]["contributionsCollection"]
    cal = coll["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]

    repos = _api(f"/users/{login}/repos?per_page=100&type=owner&sort=pushed", token)
    lang_counts = collections.Counter(
        r["language"] for r in repos
        if not r["fork"] and r.get("language") and r["size"] > 0
    )

    counts = [d["contributionCount"] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current = 0
    for c in reversed(counts):
        if not c:
            break
        current += 1

    return {
        "commits": coll["totalCommitContributions"],
        "prs": _api(f"/search/issues?q=author:{login}+is:pr&per_page=1", token)["total_count"],
        "issues": _api(f"/search/issues?q=author:{login}+is:issue&per_page=1", token)["total_count"],
        "active_days": sum(1 for d in days if d["contributionCount"] > 0),
        "contributions": cal["totalContributions"],
        "weeks": [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]],
        "languages": [list(x) for x in lang_counts.most_common(5)],
        "language_total": sum(lang_counts.values()),
        "stars": sum(r.get("stargazers_count", 0) for r in repos),
        "contributed": data["data"]["user"]["repositoriesContributedTo"]["totalCount"],
        "current_streak": current,
        "longest_streak": longest,
        "as_of": datetime.date.today().strftime("%Y-%m"),
    }


def load_stats():
    cached = {}
    if STATS_PATH.exists():
        try:
            cached = json.loads(STATS_PATH.read_text(encoding="utf-8"))
        except Exception:
            cached = {}
    if os.environ.get("BENTO_OFFLINE"):
        return cached or STATS_FALLBACK
    try:
        stats = _fetch()
    except Exception as exc:  # offline, rate-limited, no token
        print(f"stats: cached values ({type(exc).__name__}: {exc})")
        return cached or STATS_FALLBACK
    STATS_PATH.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    return stats


STATS = load_stats()


def stats_card(t: Theme, w=None, h=CELL_H, stats=None):
    w = w or CELL_W
    stats = stats or STATS
    items = [
        (stats.get("stars", 0), "stars"),
        (stats.get("commits", 0), "commits"),
        (stats.get("prs", 0), "PRs"),
        (stats.get("issues", 0), "issues"),
        (stats.get("contributed", 0), "contributed"),
        (stats.get("active_days", 0), "active days"),
    ]
    body = t.text(PAD_T, 40, "GitHub", 14, t.muted)
    colw = (w - 2 * PAD_T) / 2
    for i, (value, label) in enumerate(items):
        x = PAD_T + (i % 2) * colw
        y = 84 + (i // 2) * 50
        body += t.text(x, y, f"{value:,}", 29, t.ink, 650)
        body += t.text(x, y + 19, label, 11.5, t.muted, 500, mono=True)
    return t.card(w, h, body)


def hero(t: Theme, w=None, h=CELL_H):
    w = w or W(3)
    cx, cy, r = w - 105, 100, 60
    body = (
        t.text(PAD_T, 78, "Hamad Noor", 46, t.bright, 650)
        + t.text(PAD_T, 110, "Full-stack, backend-focused engineer in Dubai", 14, t.muted, 500, mono=True)
        + t.text(PAD_T, 156, "Building reliable Go and Python services,", 26, t.ink, 500)
        + t.text(PAD_T, 186, "using AI with notes to engineer.", 26, t.ink, 500)
        + t.text(cx, 196, "Open to collaboration", 12, t.muted, 400, anchor="middle")
        + avatar(t, cx, cy, r)
    )
    svg = t.card(w, h, body)
    return svg.replace("</defs>", avatar_defs(t.key, cx, cy, r) + "</defs>")


def bootdev_card(t: Theme, w=W(2)):
    src = OUT / "bootdev.png"
    if not src.exists():
        urllib.request.urlretrieve("https://api.boot.dev/v1/users/public/d4d672a7-77ca-4d3c-ad0b-ab4c6555f343/thumbnail", src)
    b64 = base64.b64encode(src.read_bytes()).decode()
    iw, ih = 640, 360
    # Size the box to the image, not the image to the box: a 16:9 card with a
    # thin frame, so the picture fills it completely with no bands and no crop.
    inset = PAD + 2
    inner_w = w - 2 * inset
    inner_h = inner_w * ih / iw
    h = round(inner_h + 2 * inset)
    x, y = inset, (h - inner_h) / 2
    body = (
        f'<image href="data:image/jpeg;base64,{b64}" x="{x}" y="{y}" width="{inner_w}" height="{inner_h}" preserveAspectRatio="xMidYMid meet"/>'
    )
    svg = t.card(w, h, body)
    # Clip the image to a rounded-rect path so square image corners can
    # never poke out of the wobbly hand-drawn corners, with a slightly
    # rounder corner than the card sketch itself.
    clip_id = re.search(r'clipPath id="([^"]+)"', svg).group(1)
    svg = svg.replace('<image href=', f'<image clip-path="url(#{clip_id})" href=')
    svg = re.sub(
        rf'<clipPath id="{re.escape(clip_id)}">.*?</clipPath>',
        f'<clipPath id="{clip_id}"><rect x="{PAD}" y="{PAD}" width="{w - 2 * PAD}" height="{h - 2 * PAD}" rx="{BOOT_R}"/></clipPath>',
        svg, flags=re.S)
    return svg


PROJ_H = 160  # compact row height; two of these + a gutter line up with boot.dev
BOOT_R = 30  # corner radius for the boot.dev image clip (rounder than the card sketch)


def project_card(t: Theme, name, lines, stack, h=PROJ_H):
    body = (
        t.text(PAD_T, 32.5, name, 16.5, t.ink, 600)
        + "".join(t.text(PAD_T, 66.5 + i * 23, ln, 15) for i, ln in enumerate(lines))
        + t.text(PAD_T, h - 17, stack, 13, t.accent, 500, mono=True)
    )
    return t.card(CELL_W, h, body)


def now_card(t: Theme, h=PROJ_H):
    body = (
        t.text(PAD_T, 30.5, "Now", 14, t.muted)
        + t.text(CELL_W - PAD_T, 30.5, "Dec 2026", 11.5, t.muted, 400, anchor="end", mono=True)
        + t.text(PAD_T, 62.5, "Learning", 11.5, t.muted, 400, mono=True)
        + t.text(PAD_T, 86.5, "Kubernetes", 18, t.ink, 600)
        + t.text(PAD_T, 114.5, "Building", 11.5, t.muted, 400, mono=True)
        + t.text(PAD_T, 138.5, "Go services", 18, t.ink, 600)
    )
    return t.card(CELL_W, h, body)


def stack_card(t: Theme):
    items = ["Go", "Python", "Postgres", "Linux", "Docker", "K8s"]
    body = t.text(PAD_T, 40, "Stack", 14, t.muted)
    for i, name in enumerate(items):
        col, row = i % 2, i // 2
        body += t.chip(PAD_T + col * 116, 82 + row * 42, 108, name, h=30, size=13)
    return t.card(CELL_W, CELL_H, body)


def languages_card(t: Theme, w=None, h=CELL_H, stats=None, rows=5):
    w = w or W(2)
    stats = stats or STATS
    langs = (stats.get("languages") or [])[:rows]
    total = max(stats.get("language_total") or 0, 1)
    wide = w > 400
    bar_x = PAD_T + 92
    bar_w = w - bar_x - 70
    body = (
        t.text(PAD_T, 40, "Languages", 14, t.muted)
        + t.text(w - PAD_T, 40, "by repo count",
                 11.5, t.muted, 400, anchor="end", mono=True)
    )
    if not langs:
        return t.card(w, h, body + t.text(28, 96, "no language data yet", 12, t.muted))
    step, y0 = (28, 82)
    for i, (name, count) in enumerate(langs):
        y = y0 + i * step
        pct = count / total
        body += t.text(PAD_T, y, name, 15.5, t.ink, 500)
        body += (f'<path d="M{bar_x} {y - 4} H{bar_x + bar_w}" stroke="{t.stroke}" '
                 f'stroke-opacity="0.16" stroke-width="7" stroke-linecap="round"/>')
        body += (f'<path d="M{bar_x} {y - 4} H{bar_x + bar_w * pct:.1f}" stroke="{t.accent}" '
                 f'stroke-opacity="0.8" stroke-width="7" stroke-linecap="round"/>')
        body += t.text(w - PAD_T, y, f"{pct * 100:.0f}%", 12.5, t.muted, 500, anchor="end", mono=True)
    return t.card(w, h, body)


def contrib_card(t: Theme, w=None, h=CELL_H, stats=None):
    w = w or W(2)
    stats = stats or STATS
    weeks = [x for x in (stats.get("weeks") or []) if x]
    wide = w > 400
    body = (
        t.text(PAD_T, 40, "Contributions", 14, t.muted)
        + t.text(w - PAD_T, 40, "last 12 months",
                 11.5, t.muted, 400, anchor="end", mono=True)
    )
    if not wide:
        cols, cell, gap = 27, 6, 2
        spans = [weeks[-2 * cols:-cols], weeks[-cols:]]
        y0, foot = 70, 204
    else:
        cols = 53
        cell, gap = (12, 4) if w > 800 else (8, 2)
        spans = [weeks[-cols:]]
        y0, foot = (70, h - 30) if w > 800 else (76, h - 42)
    grid_w = cols * (cell + gap) - gap
    x0 = PAD_T + ((w - 2 * PAD_T) - grid_w) / 2
    block_h = 7 * (cell + gap) - gap
    for bi, block in enumerate(spans):
        by = y0 + bi * (block_h + 12)
        for ci, week in enumerate(block):
            for di, count in enumerate(week):
                x, y = x0 + ci * (cell + gap), by + di * (cell + gap)
                if not count:
                    body += (f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="1.5" '
                             f'fill="none" stroke="{t.stroke}" stroke-opacity="0.18"/>')
                else:
                    op = 0.32 if count < 3 else (0.58 if count < 6 else 0.88)
                    body += (f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="1.5" '
                             f'fill="{t.accent}" fill-opacity="{op}"/>')
    streak = (f"{stats.get('current_streak', 0)} day streak · "
              f"longest {stats.get('longest_streak', 0)}")
    if wide:
        streak += f" · {stats.get('contributions', 0):,} contributions"
    body += t.text(PAD_T, foot, streak, 12.5, t.muted, 400, mono=True)
    return t.card(w, h, body)


def band(t: Theme, w=None, h=124):
    w = w or W(3)
    body = (
        t.text(PAD_T, 40, "Working principle", 14, t.muted)
        + t.text(PAD_T, 74, "Understand the layer below the one you're working on.", 22, t.ink, 500)
        + t.text(PAD_T, 102, "Backend services · Linux · Dubai", 13.5, t.muted)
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
<desc id="desc">Bento profile: backend developer in Dubai. Selected work: gator, go-server-docker, rag-search-engine, kubernetes-deployment-labs.</desc>
<rect width="{w}" height="{h}" fill="none"/>
{groups}
</svg>
'''


def wide_cards(t: Theme):
    return {
        "hero": hero(t),
        "bootdev": bootdev_card(t),
        "p1": project_card(t, "gator",
                           ["Fetches RSS feeds, stores", "posts, and serves them", "from Postgres."], "Go · Postgres"),
        "p2": project_card(t, "go-server-docker",
                           ["Builds a Go service into", "an image and runs it", "in a container."], "Go · Docker"),
        "p3": project_card(t, "rag-search-engine",
                           ["Chunks, embeds, and ranks", "documents by hand to show", "what libraries hide."], "Python · Postgres"),
        "p4": project_card(t, "kubernetes-deployment-labs",
                           ["Deploys backends, breaks", "them, and recovers them", "until manifests hold."], "K8s · YAML"),
        "now": now_card(t),
        "stack": stack_card(t),
        "languages": languages_card(t, CELL_W),
        "stats": stats_card(t),
        "contrib": contrib_card(t, W(3)),
        "band": band(t),
    }


def wide(t: Theme):
    cards = wide_cards(t)
    step, gap = CELL_W + GUT, GUT

    def hh(n):
        return int(cards[n].split('height="', 1)[1].split('"', 1)[0])

    row2 = hh("hero") + gap
    row3 = row2 + hh("bootdev") + gap
    row4 = row3 + hh("p3") + gap
    row5 = row4 + hh("stack") + gap
    row6 = row5 + hh("contrib") + gap
    pos = {
        # full-width hero
        "hero": (0, 0),
        # boot.dev (16:9) beside two stacked compact projects
        "bootdev": (0, row2),
        "p1": (2 * step, row2), "p2": (2 * step, row2 + hh("p1") + gap),
        # projects continue under boot.dev, then the small cards
        "p3": (0, row3), "p4": (step, row3), "now": (2 * step, row3),
        "stack": (0, row4), "stats": (step, row4), "languages": (2 * step, row4),
        "contrib": (0, row5),
        "band": (0, row6),
    }
    bottom = max(y + hh(n) for n, (x, y) in pos.items())
    return compose(t, cards, pos, W(3) + 48, bottom + 48)


def narrow(t: Theme):
    cards = {
        "hero": mobile_hero(t),
        "bootdev": bootdev_card(t, CELL_W),
        "p1": wide_cards(t)["p1"], "p2": wide_cards(t)["p2"],
        "p3": wide_cards(t)["p3"], "p4": wide_cards(t)["p4"],
        "now": now_card(t),
        "stack": stack_card(t),
        "languages": languages_card(t, CELL_W),
        "stats": stats_card(t),
        "contrib": contrib_card(t, CELL_W),
        "band": mobile_band(t),
    }
    order = ["hero", "bootdev", "p1", "p2", "p3", "p4", "now", "stack",
             "languages", "stats", "contrib", "band"]
    pos, y = {}, 0
    for name in order:
        svg = cards[name]
        h = int(svg.split('height="', 1)[1].split('"', 1)[0])
        pos[name] = (0, y)
        y += h + GUT
    return compose(t, cards, pos, CELL_W + 48, y - GUT + 48)


def mobile_hero(t: Theme):
    cx, cy, r = 44, 56, 34
    body = (
        t.text(88, 50, "Hamad Noor", 28, t.bright, 650)
        + t.text(88, 74, "Backend engineer in Dubai", 10.5, t.muted, 500, mono=True)
        + t.text(PAD_T, 152, "Building reliable Go and", 18, t.ink, 500)
        + t.text(PAD_T, 178, "Python services, using AI", 18, t.ink, 500)
        + t.text(PAD_T, 204, "with notes to engineer.", 18, t.ink, 500)
        + f'<path d="M{PAD_T} 222 H{CELL_W - PAD_T}" stroke="{t.stroke}"/>'
        + t.text(PAD_T, 248, "Open to collaboration", 10.5, t.muted)
        + avatar(t, cx, cy, r)
    )
    svg = t.card(CELL_W, 272, body)
    return svg.replace("</defs>", avatar_defs(t.key, cx, cy, r) + "</defs>")


def mobile_band(t: Theme):
    body = (
        t.text(PAD_T, 40, "Working principle", 14, t.muted)
        + t.text(PAD_T, 80, "Understand the layer", 20, t.ink, 500)
        + t.text(PAD_T, 106, "below the one you're", 20, t.ink, 500)
        + t.text(PAD_T, 132, "working on.", 20, t.ink, 500)
        + t.text(PAD_T, 168, "Backend services · Linux · Dubai", 12.5, t.muted)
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
       "rag-search-engine, kubernetes-deployment-labs.")
readme = f'''<p align="center">
  <img src="bento/banner.jpg" alt="Hamad Noor — banner" width="800">
</p>

<br>

<div align="center">

**Full-stack, backend-focused engineer in Dubai building reliable Go and Python services, using AI with notes to engineer.**

<a href="mailto:&#110;&#104;&#97;&#109;&#97;&#100;&#57;&#49;&#57;&#64;&#103;&#109;&#97;&#105;&#108;&#46;&#99;&#111;&#109;">Email</a> · <a href="https://linkedin.com/in/hn04">LinkedIn</a> · <a href="https://github.com/Hamadn">GitHub</a>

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

- **[gator](https://github.com/Hamadn/gator)** — Fetches RSS feeds, stores posts, and serves them from Postgres. `Go · Postgres`
- **[go-server-docker](https://github.com/Hamadn/go-server-docker)** — Builds a Go service into an image and runs it in a container. `Go · Docker`
- **[rag-search-engine](https://github.com/Hamadn/rag-search-engine)** — Chunks, embeds, and ranks documents by hand to show what libraries hide. `Python · Postgres`
- **[kubernetes-deployment-labs](https://github.com/Hamadn/kubernetes-deployment-labs)** — Deploys backends, breaks them, and recovers them until the manifests hold. `K8s · YAML`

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

'''
README_PATH = (OUT.parent / "README.md") if OUT.name == "bento" else (OUT / "README.bento.md")
README_PATH.write_text(readme, encoding="utf-8")

for f in ["bento.svg", "bento-light.svg", "bento-mobile.svg", "bento-mobile-light.svg"]:
    print(f, (OUT / f).stat().st_size, "bytes")
print("readme:", README_PATH.stat().st_size, "bytes →", README_PATH)
