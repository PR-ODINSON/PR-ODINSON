#!/usr/bin/env python3
"""Tests for scripts/render_readme_cards.py. Stdlib only:

    python3 -m unittest discover -s tests -v

The daily GitHub Action redraws the profile cards unattended, so the parts
that can silently break (calendar parsing, stats maths, SVG validity) are
covered here against fixtures instead of the live page.
"""

import importlib.util
import unittest
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "cards", ROOT / "scripts" / "render_readme_cards.py")
cards = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cards)


def calendar_html(days):
    """Build calendar markup shaped like github.com/users/<name>/contributions."""
    cells = []
    for i, (d, level, count) in enumerate(days):
        cid = f"contribution-day-component-0-{i}"
        cells.append(
            f'<td tabindex="0" data-date="{d}" id="{cid}" data-level="{level}" '
            f'role="gridcell" class="ContributionCalendar-day"></td>'
            f'<tool-tip for="{cid}" class="sr-only">'
            + (f"No contributions on {d}." if count == 0
               else f"{count} contributions on {d}.")
            + "</tool-tip>")
    return "<table><tr>" + "".join(cells) + "</tr></table>"


def year_of_days(start=date(2025, 12, 14), n=367, hot=None):
    hot = hot or {}
    return [{"date": (start + timedelta(days=i)).isoformat(),
             "level": 0, "count": hot.get(i, 0)} for i in range(n)]


class ParseContributions(unittest.TestCase):
    def test_parses_dates_levels_and_counts(self):
        days = [(f"2026-01-{(i % 28) + 1:02d}", i % 5, i) for i in range(310)]
        # duplicate dates collapse by component id, so use unique dates
        base = date(2025, 1, 1)
        days = [((base + timedelta(days=i)).isoformat(), i % 5, i % 7)
                for i in range(310)]
        parsed = cards.parse_contributions(calendar_html(days))
        self.assertEqual(len(parsed), 310)
        self.assertEqual(parsed[0], {"date": "2025-01-01", "level": 0, "count": 0})
        self.assertEqual(parsed[6]["count"], 6)
        self.assertEqual(parsed, sorted(parsed, key=lambda d: d["date"]))

    def test_no_contributions_counts_as_zero(self):
        base = date(2025, 1, 1)
        days = [((base + timedelta(days=i)).isoformat(), 0, 0) for i in range(305)]
        parsed = cards.parse_contributions(calendar_html(days))
        self.assertTrue(all(d["count"] == 0 for d in parsed))

    def test_markup_change_raises_instead_of_empty_graph(self):
        with self.assertRaises(RuntimeError):
            cards.parse_contributions("<html><body>new layout</body></html>")


class Stats(unittest.TestCase):
    def test_total_active_and_busiest(self):
        days = year_of_days(hot={10: 5, 100: 29, 200: 3})
        st = cards.stats(days)
        self.assertEqual(st["total"], 37)
        self.assertEqual(st["active"], 3)
        self.assertEqual(st["busiest"][1], 29)
        self.assertEqual(st["span"], 367)

    def test_monthly_buckets_cover_last_12_months(self):
        days = year_of_days(hot={0: 4})  # 2025-12-14, outside the 12 buckets
        st = cards.stats(days)
        self.assertEqual(len(st["monthly"]), 12)
        self.assertEqual(sum(c for _, _, c in st["monthly"]), 0)
        months = [(y, m) for y, m, _ in st["monthly"]]
        self.assertEqual(months, sorted(months))
        self.assertEqual(months[-1], (2026, 12))


class RenderedCards(unittest.TestCase):
    def test_activity_shows_real_total(self):
        st = cards.stats(year_of_days(hot={100: 29, 101: 1}))
        svg = cards.activity(st)
        ET.fromstring(svg)
        self.assertIn(">30<", svg)
        self.assertIn("29", svg)

    def test_heatmap_is_valid_svg_with_every_day(self):
        days = year_of_days(hot={50: 4})
        svg = cards.heatmap(days)
        ET.fromstring(svg)
        self.assertIn("4 contributions", svg)

    def test_hero_uses_ascii_portrait_when_present(self):
        svg = cards.hero()
        ET.fromstring(svg)
        self.assertIn("Prithviraj", svg)
        if (ROOT / "data" / "ascii-portrait.txt").exists():
            self.assertIn("@", svg)

    def test_reduced_motion_disables_animation(self):
        self.assertIn("prefers-reduced-motion", cards.ANIM_CSS)


if __name__ == "__main__":
    unittest.main()
