"""Offline tests for the bapsla toolchain.  Run: .venv/bin/python -m unittest discover -s tests"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bapsla import content, history, render, tagger, templating, vicharan  # noqa: E402

FIX = Path(__file__).parent / "fixtures"


class VicharanParserTest(unittest.TestCase):
    def setUp(self):
        self.url = "https://www.baps.org/Vicharan/2026/08-November-2026-32144.aspx"
        self.page = vicharan.parse_day_page(self.url, (FIX / "day_page.html").read_text(encoding="utf-8"))

    def test_page_metadata(self):
        self.assertEqual(self.page.page_id, "32144")
        self.assertEqual(self.page.date, "2026-11-08")
        self.assertEqual(self.page.location, "Gondal, India")
        self.assertEqual(self.page.guru, "mahant-swami")
        self.assertEqual(self.page.video_ids, ["lx9HJINZ8as"])

    def test_images_deduplicated_with_captions_and_full_size(self):
        self.assertEqual(len(self.page.images), 2)
        first = self.page.images[0]
        self.assertEqual(first.media_id, "881494")
        self.assertEqual(first.caption, "Swamishri performs his daily puja")
        self.assertIn("/FullSizeImages/", first.full_url)
        self.assertIn("/FullSizeImages/", vicharan.full_size_url("/x/Webimages/a.jpg"))

    def test_range_slug_date(self):
        url = "https://www.baps.org/Vicharan/2012/11--12-January-2012-3146.aspx"
        self.assertEqual(vicharan.parse_date(url, ""), "2012-01-11")
        self.assertTrue(vicharan._in_month(url, 1))
        self.assertFalse(vicharan._in_month(url, 2))


class TaggerTest(unittest.TestCase):
    def test_swamishri_is_era_aware(self):
        self.assertIn("subject:mahant-swami", tagger.tag_caption("Swamishri performs puja", page_guru="mahant-swami"))
        old = tagger.tag_caption("Swamishri performs puja", page_guru="pramukh-swami")
        self.assertIn("subject:pramukh-swami", old)
        self.assertNotIn("subject:mahant-swami", old)

    def test_murti_caption(self):
        tags = tagger.tag_caption("Shri Harikrishna Maharaj and Shri Gunatitanand Swami Maharaj")
        self.assertIn("subject:bhagwan-swaminarayan", tags)
        self.assertIn("subject:gunatitanand-swami", tags)
        self.assertIn("subject:murti", tags)
        self.assertNotIn("subject:mahant-swami", tags)


class ContentTest(unittest.TestCase):
    def test_parse_vato_pairs_gujarati_and_english(self):
        recs = content.parse_vato_page((FIX / "vato_page.html").read_text(encoding="utf-8"), 1)
        self.assertEqual(len(recs), 1)
        r = recs[0]
        self.assertEqual(r["ref"], "Swamini Vat 1.11")
        self.assertTrue(r["text_gu"].startswith("માયા"))
        self.assertTrue(r["text_en"].startswith("Maya"))
        self.assertNotIn("<", r["text_en"])

    def test_excerpt_keeps_whole_sentences(self):
        text = "First sentence here. Second sentence is longer than the limit allows for sure."
        self.assertEqual(content.excerpt(text, 30), "First sentence here.")


class TemplatingTest(unittest.TestCase):
    def test_vars_conditionals_indirect_and_escaping(self):
        ctx = {"slot": "hero", "hero_html": "<img>", "hero_label": "A&B", "t": "<x>", "flag": True}
        out = templating.render_string("{{$slot._html}}|{{$slot._label}}|{{t}}|{{#if flag}}y{{else}}n{{/if}}"
                                       "|{{#if missing}}y{{else}}n{{/if}}", ctx)
        self.assertEqual(out, "<img>|A&amp;B|&lt;x&gt;|y|n")

    def test_include_params_resolve_at_vars(self):
        out = templating.render_string("{{> partials/rect-photo.html slot=hero x=1 y=2 w=@bw h=4}}",
                                       {"bw": 300, "hero_html": "", "hero_class": ""})
        self.assertIn("width:300px;height:4px", out)
        self.assertEqual(render._geometry(out)["hero"], (1.0, 2.0, 300.0, 4.0))


class CropMathTest(unittest.TestCase):
    def test_object_position_follows_focal_point(self):
        # Wide image into a tall box: horizontal crop should move toward the face on the right.
        px, py = render._object_position(3000, 1000, 500, 700, [0.85, 0.4])
        self.assertGreater(px, 80)
        self.assertEqual(py, 50.0)
        # Tall image into a wide box: keep a top-third face in frame (not centred crop).
        px, py = render._object_position(1000, 3000, 1900, 1080, [0.5, 0.2])
        self.assertLess(py, 25)

    def test_zoom_centres_focal_and_never_leaves_gaps(self):
        res = {"width": 1200, "height": 800, "focal": [0.63, 0.1], "path": "x.jpg"}
        with mock.patch.object(render, "resample_for_box", lambda p, *a: Path(p)):
            _h, _c, info = render._slot_html(res, 500, 500, None, 2.0)
            self.assertEqual(info["fit"], "zoom")
            self.assertAlmostEqual(info["scale"], 1.25, places=3)  # cover 0.625 x 2
            left, top = info["offset"]
            self.assertEqual(left, round(250 - 0.63 * 1500))
            self.assertEqual(top, 0)  # focal near the top: clamped so no empty band
            _h, _c, info = render._slot_html({**res, "focal": [1.0, 1.0]}, 500, 500, None, 2.0)
            self.assertEqual(info["offset"], [500 - 1500, 500 - 1000])

    def test_upscale_factor(self):
        self.assertAlmostEqual(render._scale_needed(1200, 800, 1900, 1080, "cover"), 1.583, places=3)


class HistoryTest(unittest.TestCase):
    def test_record_and_read_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            orig = history.HISTORY
            history.HISTORY = Path(tmp)
            try:
                history.record("feedback", "note", design_id="x", note="ok")
                history.record("designs", "render", design_id="x")
                rows = history.read("feedback")
                self.assertEqual(rows[0]["note"], "ok")
                self.assertEqual(len(history.read()), 2)
                self.assertEqual(json.loads((Path(tmp) / "designs.jsonl").read_text())["action"], "render")
            finally:
                history.HISTORY = orig


if __name__ == "__main__":
    unittest.main()
