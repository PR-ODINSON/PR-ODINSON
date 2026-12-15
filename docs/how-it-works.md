# How this profile README works

Every card on the profile is an animated SVG drawn by one Python script,
[`scripts/render_readme_cards.py`](../scripts/render_readme_cards.py), and
redrawn every morning by a GitHub Action. No JavaScript, no third-party
stat services, nothing that can go down or rate-limit the profile.

## The trick

A GitHub README cannot run JavaScript or load CSS. GitHub strips scripts,
styles and most attributes from README HTML; what survives is `<img>`, `<a>`,
`<picture>`, `width` and `align`.

But an SVG shown through `<img>` is a self-contained document. It cannot
load external resources, yet its own `<style>` block runs, so CSS keyframes
work, and so does SMIL (`<animate>`, `<set>`). That is enough for:

- staggered entrances (name rises, tiles swing up, bars grow, graph pops in
  left to right), timed so the page plays top to bottom;
- a shine sweeping across the surname, via an animated gradient;
- tile numbers counting up, as SMIL `<set>` frames, because CSS cannot
  change text;
- an ASCII portrait that prints in row by row
  ([`data/ascii-portrait.txt`](../data/ascii-portrait.txt));
- everything switching off under `prefers-reduced-motion`.

Fonts have the same constraint: an `<img>` SVG cannot fetch Google Fonts, so
each font is subset to the characters actually used and embedded as a base64
WOFF2 data URI. See [`fonts/README.md`](../fonts/README.md).

## The data

`scripts/render_readme_cards.py` scrapes the public contribution calendar at
`github.com/users/PR-ODINSON/contributions` (no auth needed), caches it in
[`data/contributions.json`](../data/contributions.json), and renders the
heatmap and monthly activity cards from it. If the fetch or parse ever fails,
it falls back to the cached data instead of rendering an empty graph, and the
parser raises on markup changes rather than silently producing zeros. The
parser and stats maths are covered by
[`tests/test_render_readme_cards.py`](../tests/test_render_readme_cards.py):

```bash
python3 -m unittest discover -s tests -v
```

## Layout notes

Spacing is baked into the SVGs themselves. The README card block has no
blank lines, and cards in a row sit on one line at `width="33.333%"` with no
spaces between them, so GitHub adds no gaps of its own. The "What I'm
coding" title ships in dark and light variants, swapped with a `<picture>`
element keyed to `prefers-color-scheme`.

## Running it

```bash
python3 scripts/render_readme_cards.py            # fetch fresh data, render
python3 scripts/render_readme_cards.py --offline  # render from cached data
STATIC=1 python3 scripts/render_readme_cards.py   # end-state, no animation
```

`STATIC=1` exists for screenshots and visual checks: animations are omitted
entirely, so every element sits at its final state. In the animated version,
initial states live only in keyframes, never inline, so disabling animation
(reduced motion, or a renderer without CSS) still shows the finished card.

The daily redraw is
[`.github/workflows/render-cards.yml`](../.github/workflows/render-cards.yml):
cron at 03:30 UTC (09:00 IST), plus on push and manual dispatch. It commits
only when the cards actually changed.

## Forking this for your own profile

1. Change `USERNAME` and the content constants (name, tiles, repos) in
   `scripts/render_readme_cards.py`.
2. Replace `data/ascii-portrait.txt` with your own ASCII art, or delete it
   and the hero falls back to a constellation.
3. Keep the README card block free of blank lines.
4. Note that workflow files under `.github/workflows/` need to be committed
   by an account with workflows permission; some integrations cannot write
   them.

Inspired by [Avi Vashishta's write-up](https://www.avivashishta.com/blog/github-profile-readme-animated-svg-cards)
of the same technique. The code here is an independent implementation with
its own design and content.
