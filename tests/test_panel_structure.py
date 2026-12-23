"""Ensure dashboard panels remain independently visible when switched."""
from html.parser import HTMLParser
from pathlib import Path
import unittest


class PanelParser(HTMLParser):
    void = set("area base br col embed hr img input link meta param source track wbr".split())

    def __init__(self):
        super().__init__()
        self.stack = []
        self.parents = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.parents[attrs["id"]] = list(self.stack)
        if tag not in self.void:
            self.stack.append((tag, attrs.get("id"), attrs.get("class", "")))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break


class PanelStructureTests(unittest.TestCase):
    def test_donor_panels_are_siblings(self):
        parser = PanelParser()
        parser.feed((Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8"))
        panels = ("overview-panel", "blood-panel", "donor-profile-panel", "medical-panel", "donations-panel")
        parents = [parser.parents[panel] for panel in panels]
        self.assertTrue(all(parent == parents[0] for parent in parents))
        self.assertIn("dash-main", parents[0][-1][2].split())
