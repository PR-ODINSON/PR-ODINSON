# Fonts

An SVG shown through `<img>` cannot load external fonts, so each card embeds
the fonts it uses as base64 WOFF2 data URIs. The subset fonts live here as
base64 text files (`*.woff2.b64`), which keeps the repository text-only and
lets the render script embed them with no build step or dependencies.

| File | Family | Used for |
|---|---|---|
| `serif.woff2.b64` | Noto Serif Display | display headlines, big numbers |
| `serif-italic.woff2.b64` | Noto Serif Display Italic | surname, tile numbers, accents |
| `space-grotesk.woff2.b64` | Space Grotesk | body text |
| `geist-mono.woff2.b64` | Geist Mono | labels, stats, ASCII portrait |

Each font is subset with `pyftsubset` to printable ASCII plus the few extra
glyphs the cards use (·, –, —, ’, →, ↗, ★), which keeps every embedded font
in the 12–21 KB range.

All four families are licensed under the SIL Open Font License 1.1, which
permits redistribution and embedding, including in subset form:

- Noto Serif Display — Google, OFL 1.1
- Space Grotesk — Florian Karsten, OFL 1.1
- Geist Mono — Vercel, OFL 1.1
