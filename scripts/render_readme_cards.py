#!/usr/bin/env python3
"""
Render animated SVG cards for the PR-ODINSON GitHub profile README.

Technique (after avivashishta.com/blog/github-profile-readme-animated-svg-cards):
a README cannot run JS or CSS, but an SVG shown through <img> can carry its own
<style> block, so CSS keyframes + SMIL animate inside the image. Fonts are
subset and embedded as base64 WOFF2 data URIs because an <img> SVG cannot load
external resources. Contribution data is scraped from the public calendar
endpoint, cached in data/contributions.json, and a scheduled GitHub Action
re-runs this script every morning and commits the redrawn cards.

Design: paper cards, serif display type, three saturated tiles, matched to the
layout of the reference profile but with Prithviraj's own content and colours.

Usage:
    python3 scripts/render_readme_cards.py            # fetch fresh data, render
    python3 scripts/render_readme_cards.py --offline  # render from cached data
    STATIC=1 python3 scripts/render_readme_cards.py   # end-state, no animation
"""

import json
import math
import os
import random
import re
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape as esc

ROOT = Path(__file__).resolve().parent.parent
CARDS = ROOT / "cards"
DATA_FILE = ROOT / "data" / "contributions.json"
USERNAME = "PR-ODINSON"
STATIC = os.environ.get("STATIC") == "1"

# Palette: paper, ink, and three saturated tile colours
PAPER = "#f5f2ec"
WHITE = "#fffdf8"
INK = "#161513"
MUTED = "#6f6a60"
FAINT = "#a39c8d"
BORDER = "#e0dacb"
BLUE = "#2456e6"
RED = "#e63b2e"
YELLOW = "#f5c518"

SERIF = "'Serif Display',Georgia,serif"
SANS = "'Space Grotesk','Segoe UI',Helvetica,Arial,sans-serif"
MONO = "'Geist Mono','SFMono-Regular',Consolas,monospace"

FONT_FILES = {
    "serif": ("Serif Display", "serif.woff2.b64", "normal"),
    "serif-i": ("Serif Display", "serif-italic.woff2.b64", "italic"),
    "sans": ("Space Grotesk", "space-grotesk.woff2.b64", "normal"),
    "mono": ("Geist Mono", "geist-mono.woff2.b64", "normal"),
}


def font_css(keys) -> str:
    """Embed subset fonts stored as base64 text (keeps the repo text-only)."""
    out = []
    for key in keys:
        family, fname, style = FONT_FILES[key]
        p = ROOT / "fonts" / fname
        if p.exists():
            out.append(
                f"@font-face{{font-family:'{family}';font-style:{style};"
                f"src:url(data:font/woff2;base64,{p.read_text().strip()}) "
                f"format('woff2')}}")
    return "".join(out)


ANIM_CSS = """
@keyframes rise{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes pop{from{opacity:0;transform:scale(.4)}to{opacity:1;transform:scale(1)}}
@keyframes tilein{0%{opacity:0;transform:translateY(42px) rotate(-2deg)}
  60%{opacity:1;transform:translateY(-6px) rotate(.6deg)}
  100%{opacity:1;transform:translateY(0) rotate(0)}}
@keyframes pulse{0%{opacity:.7;transform:scale(.5)}100%{opacity:0;transform:scale(2.6)}}
@keyframes nudge{0%,100%{transform:translateX(0)}50%{transform:translateX(5px)}}
.rise{animation:rise .8s cubic-bezier(.2,.7,.2,1) both}
.fade{animation:fade .9s ease both}
.grow{animation:grow .9s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box;transform-origin:bottom}
.pop{animation:pop .5s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box;transform-origin:center}
.tilein{animation:tilein .9s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box;transform-origin:center}
.ring{animation:pulse 2.6s ease-out infinite;transform-box:fill-box;transform-origin:center}
.nudge{animation:nudge 2.4s ease-in-out infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def svg_open(w, h, title, fonts=("serif", "serif-i", "sans", "mono"),
             bg=PAPER, border=BORDER, rx=22):
    css = font_css(fonts) + ("" if STATIC else ANIM_CSS)
    bg_rect = (f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{rx}" '
               f'fill="{bg}" stroke="{border}" stroke-width="2"/>') if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">'
            f"<title>{esc(title)}</title><style>{css}</style>{bg_rect}")


def text(x, y, s, size, fill=INK, family=SANS, weight=500, anchor="start",
         cls="", delay=0, spacing=None, style=""):
    st = f' style="animation-delay:{delay}ms"' if cls and delay else ""
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    fs = f' font-style="{style}"' if style else ""
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"'
            f'{ls}{fs} class="{cls}"{st}>{esc(s)}</text>')


def write_card(name: str, body: str) -> None:
    CARDS.mkdir(exist_ok=True)
    (CARDS / name).write_text(body)
    print(f"  cards/{name}  {len(body)//1024} KB")


# ---------------------------------------------------------------- data
def fetch_contributions() -> list[dict]:
    """Scrape the public contribution calendar: one entry per day."""
    url = f"https://github.com/users/{USERNAME}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    return parse_contributions(html)


def parse_contributions(html: str) -> list[dict]:
    """Parse calendar HTML into [{date, level, count}], oldest first.

    Split out from the fetch so the parser can be unit-tested against a
    fixture instead of the live page. Raises if the markup has changed
    enough that too few days parse, so callers fall back to cached data
    rather than rendering a near-empty graph.
    """
    days = {}
    for tag in re.finditer(r'<td[^>]*data-date="\d{4}-\d{2}-\d{2}"[^>]*>', html):
        t = tag.group(0)
        date_m = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', t)
        level_m = re.search(r'data-level="(\d)"', t)
        id_m = re.search(r'id="(contribution-day-component-[^"]+)"', t)
        if date_m and level_m and id_m:
            days[id_m.group(1)] = {"date": date_m.group(1),
                                   "level": int(level_m.group(1)), "count": 0}
    for m in re.finditer(r'<tool-tip[^>]*for="(contribution-day-component-[^"]+)"[^>]*>'
                         r'([^<]+)</tool-tip>', html):
        entry = days.get(m.group(1))
        if entry is None:
            continue
        cm = re.match(r"\s*(\d+|No) contribution", m.group(2))
        if cm:
            entry["count"] = 0 if cm.group(1) == "No" else int(cm.group(1))
    out = sorted(days.values(), key=lambda d: d["date"])
    if len(out) < 300:
        raise RuntimeError(f"only parsed {len(out)} days; calendar markup changed?")
    return out


def load_data(offline: bool) -> list[dict]:
    if not offline:
        try:
            days = fetch_contributions()
            DATA_FILE.parent.mkdir(exist_ok=True)
            DATA_FILE.write_text(json.dumps(
                {"username": USERNAME, "fetched": date.today().isoformat(),
                 "days": days}, indent=1))
            print(f"fetched {len(days)} days, "
                  f"{sum(d['count'] for d in days)} contributions")
            return days
        except Exception as e:  # keep last good render rather than break the profile
            print(f"fetch failed ({e}); falling back to cache", file=sys.stderr)
    return json.loads(DATA_FILE.read_text())["days"]


def stats(days: list[dict]) -> dict:
    counts = [(date.fromisoformat(d["date"]), d["count"]) for d in days]
    total = sum(c for _, c in counts)
    active = sum(1 for _, c in counts if c > 0)
    busiest = max(counts, key=lambda t: t[1])
    today = counts[-1][0]
    months, y, m = [], today.year, today.month
    for _ in range(12):
        months.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    months.reverse()
    monthly = [(yy, mm, sum(c for d, c in counts if d.year == yy and d.month == mm))
               for yy, mm in months]
    return dict(total=total, active=active, busiest=busiest, monthly=monthly,
                span=len(counts))


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
MONTHS_FULL = ("January February March April May June July August September "
               "October November December").split()


# ---------------------------------------------------------------- hero
def ascii_constellation(x0, y0, cols=46, rows=31):
    """A neural constellation printed as ASCII, row by row, like a portrait."""
    rng = random.Random(42)
    w, h = cols * 8.4, rows * 10.6
    nodes = [(rng.uniform(0, w), rng.uniform(0, h)) for _ in range(26)]
    edges = [(a, b) for i, a in enumerate(nodes) for b in nodes[i + 1:]
             if math.hypot(b[0] - a[0], b[1] - a[1]) < 105]

    def seg_dist(px, py, a, b):
        ax, ay = a; bx, by = b
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

    ramp = " .·:+*#@"
    out = []
    for r in range(rows):
        line = []
        for c in range(cols):
            px, py = c * 8.4, r * 10.6
            d_node = min(math.hypot(px - nx, py - ny) for nx, ny in nodes)
            d_edge = min((seg_dist(px, py, a, b) for a, b in edges), default=99)
            d = min(d_node, d_edge + 15)
            idx = max(0, min(len(ramp) - 1, int((22 - d) / 3.4)))
            line.append(ramp[idx] if d < 22 else " ")
        s = "".join(line).rstrip()
        if s.strip():
            out.append(
                f'<text x="{x0}" y="{y0 + r * 10.6:.0f}" font-family="{MONO}" '
                f'font-size="11.5" fill="#8a8474" xml:space="preserve" '
                f'class="fade" style="animation-delay:{250 + r * 42}ms">'
                f'{esc(s)}</text>')
    return "".join(out)


def hero() -> str:
    w, h = 1200, 470
    s = [svg_open(w, h, "Prithviraj Verma. ML architecture researcher at IIT Indore. "
                        "I build how machines think.")]
    s.append(
        f'<defs><linearGradient id="shine" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{INK}"/><stop offset=".42" stop-color="{INK}"/>'
        f'<stop offset=".52" stop-color="{BLUE}"/><stop offset=".62" stop-color="{INK}"/>'
        f'<stop offset="1" stop-color="{INK}"/>'
        + ("" if STATIC else
           '<animateTransform attributeName="gradientTransform" type="translate" '
           'values="-1 0;1 0" dur="5.5s" repeatCount="indefinite"/>')
        + "</linearGradient></defs>")
    portrait = ROOT / "data" / "ascii-portrait.txt"
    if portrait.exists():
        for r, line in enumerate(portrait.read_text().splitlines()):
            if line.strip():
                s.append(
                    f'<text x="764" y="{56 + r * 7.7:.0f}" font-family="{MONO}" '
                    f'font-size="8.6" fill="#7a7466" xml:space="preserve" '
                    f'class="fade" style="animation-delay:{250 + r * 30}ms">'
                    f'{esc(line)}</text>')
    else:
        s.append(ascii_constellation(782, 62))
    s.append(f'<rect x="56" y="52" width="9" height="9" fill="{BLUE}" class="fade"/>')
    s.append(text(76, 62, "ML ARCHITECTURE RESEARCHER · IIT INDORE", 17, MUTED,
                  MONO, cls="rise", spacing="2.5"))
    s.append(text(52, 178, "Prithviraj", 116, INK, SERIF, 400, cls="rise", delay=120))
    s.append(f'<text x="52" y="292" font-family="{SERIF}" font-size="116" '
             f'font-style="italic" fill="url(#shine)" class="rise" '
             f'style="animation-delay:240ms">Verma</text>')
    s.append(text(56, 352, "I build how machines think. CNN–ViT hybrids, attention",
                  24, "#3d3a33", SANS, 400, cls="rise", delay=380))
    s.append(text(56, 386, "and Mamba architectures, from paper to production.",
                  24, "#3d3a33", SANS, 400, cls="rise", delay=460))
    s.append(text(56, 434, "prithviraj-verma.netlify.app ↗", 19, BLUE, MONO, 500,
                  cls="rise", delay=560))
    s.append("</svg>")
    return "".join(s)


# ---------------------------------------------------------------- heatmap
def heatmap(days: list[dict]) -> str:
    w, h = 1200, 340
    s = [svg_open(w, h, "Contribution graph, in blue, refreshed daily",
                  fonts=("serif", "serif-i", "mono"))]
    s.append(f'<text x="56" y="78" font-family="{SERIF}" font-size="46" '
             f'class="rise"><tspan fill="{INK}">Every day, </tspan>'
             f'<tspan fill="{BLUE}" font-style="italic">in blue</tspan></text>')
    s.append(text(1144, 70, "REFRESHED DAILY", 16, FAINT, MONO, anchor="end",
                  cls="fade", delay=150, spacing="2.5"))
    by_date = {d["date"]: d for d in days}
    last = date.fromisoformat(days[-1]["date"])
    first_sunday = date.fromisoformat(days[0]["date"])
    first_sunday -= timedelta(days=(first_sunday.weekday() + 1) % 7)
    weeks = ((last - first_sunday).days // 7) + 1
    cell, gap = 16, 4.4
    x0, y0 = 56, 122
    scale = ["#e6e1d5", "#b9c9f5", "#7d9bf0", "#3f6ae8", "#1d44b8"]
    for wk in range(weeks):
        for dow in range(7):
            d = first_sunday + timedelta(days=wk * 7 + dow)
            if d > last:
                continue
            entry = by_date.get(d.isoformat())
            level = entry["level"] if entry else 0
            x, y = x0 + wk * (cell + gap), y0 + dow * (cell + gap)
            s.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{cell}" height="{cell}" '
                     f'rx="3.5" fill="{scale[level]}" class="pop" '
                     f'style="animation-delay:{150 + wk * 16}ms"/>')
            if dow == 0 and (wk == 0 or d.month != (d - timedelta(days=7)).month):
                s.append(text(x, y0 - 14, MONTHS[d.month - 1], 15, FAINT, MONO,
                              cls="fade", delay=150 + wk * 16))
    ly = y0 + 7 * (cell + gap) + 22
    s.append(text(56, ly + 13, "Less", 16, FAINT, MONO))
    for i, c in enumerate(scale):
        s.append(f'<rect x="{112 + i * 24}" y="{ly}" width="{cell}" height="{cell}" '
                 f'rx="3.5" fill="{c}"/>')
    s.append(text(112 + 5 * 24 + 6, ly + 13, "More", 16, FAINT, MONO))
    s.append(text(1144, ly + 13,
                  f"{sum(d['count'] for d in days)} contributions, "
                  f"{days[0]['date']} → {days[-1]['date']}",
                  16.5, MUTED, MONO, anchor="end", cls="fade", delay=1200))
    s.append("</svg>")
    return "".join(s)


# ---------------------------------------------------------------- activity
def activity(st: dict) -> str:
    w, h = 1200, 400
    s = [svg_open(w, h, "Contributions in the last 12 months, by month",
                  fonts=("serif", "serif-i", "sans", "mono"))]
    s.append(text(56, 62, "THE LAST 12 MONTHS ON GITHUB", 16.5, FAINT, MONO,
                  cls="rise", spacing="2.5"))
    s.append(f'<text x="52" y="140" font-family="{SERIF}" font-size="80" '
             f'class="rise" style="animation-delay:120ms">'
             f'<tspan fill="{INK}">{st["total"]}</tspan>'
             f'<tspan fill="{INK}" font-style="italic"> contributions</tspan></text>')
    monthly = st["monthly"]
    peak = max(c for _, _, c in monthly) or 1
    base, top = 322, 196
    slot = 800 / 12
    bw = slot * 0.56
    for i, (yy, mm, c) in enumerate(monthly):
        x = 56 + i * slot + (slot - bw) / 2
        bh = max(4, (base - top) * c / peak)
        is_peak = c == peak
        s.append(f'<rect x="{x:.0f}" y="{base - bh:.0f}" width="{bw:.0f}" '
                 f'height="{bh:.0f}" rx="4" fill="{BLUE if is_peak else INK}" '
                 f'class="grow" style="animation-delay:{250 + i * 70}ms"/>')
        if is_peak:
            s.append(text(x + bw / 2, base - bh - 14, str(c), 23, BLUE, MONO, 700,
                          anchor="middle", cls="pop", delay=250 + i * 70 + 500))
        s.append(text(x + bw / 2, base + 30, MONTHS[mm - 1], 16.5, FAINT, MONO,
                      anchor="middle", cls="fade", delay=350 + i * 70))
    s.append(f'<line x1="56" y1="{base}" x2="856" y2="{base}" stroke="{BORDER}"/>')
    best = max(monthly, key=lambda t: t[2])
    side = [
        (f"{st['active']}", f"days with a commit, of {st['span']}"),
        (f"{best[2]}", f"in {MONTHS_FULL[best[1] - 1]}, the best month"),
        (f"{st['busiest'][1]}", "on the busiest day"),
    ]
    for i, (num, cap) in enumerate(side):
        y = 128 + i * 108
        if i:
            s.append(f'<line x1="916" y1="{y - 62}" x2="1144" y2="{y - 62}" '
                     f'stroke="{BORDER}"/>')
        s.append(text(916, y, num, 56, INK, SERIF, 400, cls="rise",
                      delay=300 + i * 160))
        s.append(text(918, y + 30, cap, 18.5, MUTED, SANS, 400, cls="fade",
                      delay=420 + i * 160))
    s.append("</svg>")
    return "".join(s)


# ---------------------------------------------------------------- tiles
def tile(name, label, bg, fg, sub_fg, big_frames, small_lines, delay):
    """big_frames: list of strings for a SMIL count-up, last one stays."""
    w, h = 400, 300
    s = [svg_open(w, h, f"{label}: {big_frames[-1]}", bg=bg, border=bg)]
    s.append(f'<g class="tilein" style="animation-delay:{delay}ms">')
    s.append(text(30, 56, label, 19, fg, MONO, 600, spacing="3.5"))
    s.append(f'<text x="336" y="60" font-family="{SANS}" font-size="30" '
             f'fill="{fg}" class="nudge">↗</text>')
    if STATIC or len(big_frames) == 1:
        s.append(text(28, 168, big_frames[-1], 54, fg, SERIF, 400, style="italic",
                      cls="rise", delay=delay + 250))
    else:
        step = 90
        for i, frame in enumerate(big_frames):
            begin = delay + 250 + i * step
            hide = (f'<set attributeName="visibility" to="hidden" '
                    f'begin="{begin + step}ms"/>') if i < len(big_frames) - 1 else ""
            s.append(f'<text x="28" y="168" font-family="{SERIF}" font-size="54" '
                     f'font-style="italic" fill="{fg}" visibility="hidden">'
                     f'<set attributeName="visibility" to="visible" '
                     f'begin="{begin}ms"/>{hide}{esc(frame)}</text>')
    for i, line in enumerate(small_lines):
        s.append(text(30, 216 + i * 30, line, 20.5, sub_fg, SANS, 400))
    s.append("</g></svg>")
    write_card(name, "".join(s))


# ---------------------------------------------------------------- coding
def title_coding(name, fill):
    w, h = 1200, 96
    s = [svg_open(w, h, "What I'm coding", fonts=("serif-i",), bg=None)]
    s.append(text(4, 66, "What I’m coding", 54, fill, SERIF, 400, style="italic",
                  cls="rise"))
    s.append("</svg>")
    write_card(name, "".join(s))


REPOS = [
    ("repo-startup-validator.svg", BLUE, "Startup_validator",
     ["Six agents turn a startup idea", "into a scorecard backed by",
      "cited evidence, live."],
     "TypeScript · LangChain.js · NestJS"),
    ("repo-telemedicine.svg", RED, "TeleMedicine-SIH",
     ["Video consults, AI health help,", "prescription OCR and e-pharmacy",
      "in one connected system."],
     "TypeScript · React · WebRTC"),
    ("repo-careerbuddy.svg", "#c79a00", "CareerBuddy",
     ["Resume intelligence, ATS scoring", "and ML job matching for",
      "students and counselors."],
     "TypeScript · Next.js · Docker"),
]


def repo_card(fname, accent, title, lines, tags, delay):
    w, h = 400, 262
    s = [svg_open(w, h, title, fonts=("sans", "mono"), bg=WHITE)]
    s.append(f'<g class="rise" style="animation-delay:{delay}ms">')
    s.append(f'<rect x="30" y="36" width="10" height="10" fill="{accent}"/>')
    s.append(text(52, 48, title, 21, INK, MONO, 600))
    for i, line in enumerate(lines):
        s.append(text(30, 96 + i * 31, line, 21, "#4a463d", SANS, 400))
    s.append(text(30, 228, tags, 17, FAINT, MONO))
    s.append("</g></svg>")
    write_card(fname, "".join(s))


# ---------------------------------------------------------------- main
def main() -> None:
    days = load_data(offline="--offline" in sys.argv)
    st = stats(days)
    print(f"total={st['total']} active={st['active']} busiest={st['busiest']}")
    write_card("hero.svg", hero())
    write_card("heatmap.svg", heatmap(days))
    write_card("activity.svg", activity(st))
    tile("research.svg", "RESEARCH", BLUE, "#ffffff", "#d7e0fb",
         [f"{i} IEEE papers" for i in range(4)],
         ["Patent No. 600973, granted.", "Mamba research at IIT Indore,",
          "16+ architectures benchmarked."], 150)
    tile("build.svg", "BUILD", RED, "#ffffff", "#fbd9d4",
         [f"{i} agents" for i in range(7)],
         ["StartupX validates startup ideas", "autonomously. Plus TeleMedicine,",
          "CareerBuddy and KhetiBuddy."], 300)
    tile("write.svg", "WRITE", YELLOW, INK, "#5c4d05",
         ["ML notes"],
         ["How models actually work,", "explained plainly on Medium,",
          "for builders and researchers."], 450)
    title_coding("title-coding-light.svg", INK)
    title_coding("title-coding-dark.svg", "#e8ecef")
    for i, repo in enumerate(REPOS):
        repo_card(*repo, delay=200 + i * 150)


if __name__ == "__main__":
    main()
