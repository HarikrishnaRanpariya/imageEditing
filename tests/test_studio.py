"""Tests for the studio refactor: finishing masks, coordinator planning, cutout alpha cleanup, layout registry."""
from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bapsla import config, coordinator, finishing, layout_ctx  # noqa: E402
from bapsla.cutout import clean_alpha, cutout_qa  # noqa: E402


class FinishingTest(unittest.TestCase):
    def test_look_never_changes_protected_region(self):
        tmp = ROOT / ".cache" / "finish-test.png"
        tmp.parent.mkdir(exist_ok=True)
        rng = np.random.default_rng(0)
        arr = (rng.random((300, 400, 3)) * 255).astype(np.uint8)
        Image.fromarray(arr).save(tmp)
        finishing.apply_look(tmp, "cinematic", protect=[[100, 80, 150, 120]], feather=0)
        out = np.asarray(Image.open(tmp).convert("RGB")).astype(int)
        inner = (slice(90, 190), slice(110, 240))  # inside the protected box, away from the sharpen halo
        # only the (colour-neutral) unsharp mask may touch protected pixels — mean colour must stay equal
        self.assertLess(abs(out[inner].mean() - arr[inner].mean()), 1.0)
        self.assertGreater(np.abs(out[:60].astype(int) - arr[:60]).mean(), 1.0)  # unprotected area is graded

    def test_all_looks_are_valid(self):
        for name, look in finishing.looks().items():
            for op in look["ops"]:
                self.assertIn(op["op"], {*finishing.OPS, "sharpen"}, name)


class CoordinatorTest(unittest.TestCase):
    today = date(2026, 11, 24)  # Tuesday

    def test_multi_request_plan(self):
        p = coordinator.plan('ravi sabha this sunday plus diwali backdrop and a charities talk on "Blood Drive"',
                             today=self.today)
        kinds = [s.get("category") or s.get("program") for s in p["steps"]]
        self.assertEqual(kinds, ["ravi-sabha", "festival", "professional"])
        self.assertEqual(p["steps"][0]["args"]["event_date"], "2026-11-29")
        self.assertEqual(p["steps"][2]["args"]["title"], "Blood Drive")
        self.assertNotIn("event_date", p["steps"][1]["args"])  # festival date comes from the calendar

    def test_bare_and_splits_kinds(self):
        p = coordinator.plan('kirtan and pravachan on "Nishchay" next saturday', today=self.today)
        self.assertEqual([s["category"] for s in p["steps"]], ["kirtan", "pravachan"])

    def test_dates_and_styles(self):
        self.assertEqual(coordinator.resolve_date("next saturday", self.today), date(2026, 11, 28))
        p = coordinator.plan("satsang shibir on 2026-12-06 cinematic animated", today=self.today)
        a = p["steps"][0]["args"]
        self.assertEqual((a["title"], a["look"], a["animate"]), ("Satsang Shibir", "cinematic", True))


class CutoutTest(unittest.TestCase):
    def test_holes_filled_and_stray_blobs_removed(self):
        a = np.zeros((200, 200), np.uint8)
        a[40:180, 60:140] = 255
        a[90:110, 90:110] = 0          # see-through hole inside the subject
        a[5:15, 5:15] = 255            # stray blob in the background
        out, stats = clean_alpha(a, feather=0, base_fade=0)
        self.assertEqual(out[100, 100], 255)
        self.assertEqual(out[10, 10], 0)
        self.assertGreater(stats["holes_filled"], 300)

    def test_gate_rejects_clipped_subject(self):
        a = np.zeros((200, 200), np.uint8)
        a[50:200, 0:120] = 255         # touches the left edge
        self.assertTrue(any("edge" in i for i in cutout_qa({"coverage": 0.4, "fragments": 1}, [], a)))

    def test_gate_rejects_thin_attachments(self):
        a = np.zeros((400, 400), np.uint8)
        a[120:380, 140:260] = 255      # body
        a[60:380, 262:270] = 255       # chair rail hugging the body
        a[60:68, 262:340] = 255        # rail top bar sticking out
        issues = cutout_qa({"coverage": 0.3, "fragments": 1}, [], a)
        self.assertTrue(any("thin attachments" in i for i in issues), issues)
        a[60:380, 262:270] = 0
        a[60:68, 262:340] = 0
        self.assertEqual(cutout_qa({"coverage": 0.3, "fragments": 1}, [], a), [])


class BlendTest(unittest.TestCase):
    def test_face_lands_inside_dissolve_and_head_size_is_matched(self):
        from bapsla import plates, render
        lay = plates.blend_layout(1200, 800, [[0.45, 0.2, 0.1, 0.2]], 640, 728, face_h=0.15)
        f0x, f0y, f1x, f1y = lay["face"]
        self.assertAlmostEqual((f1y - f0y) / 728, 0.15, places=3)
        self.assertAlmostEqual((f0x + f1x) / 2, 320, delta=1)
        photo = {"width": 1200, "height": 800, "faces": [[0.45, 0.2, 0.1, 0.2]]}
        self.assertTrue(render._blend_ok(photo, (640, 728), face_h=0.15))
        edge = {**photo, "faces": [[0.88, 0.2, 0.1, 0.2]]}  # face at the photo's edge would sit in the fade
        self.assertFalse(render._blend_ok(edge, (640, 728), face_h=0.15))


class ConceptTest(unittest.TestCase):
    def test_scaffold_is_draft_until_thinking_is_written_and_suggests_fitting_motifs(self):
        import tempfile
        from unittest import mock
        from bapsla import concept
        spec = {"id": "t-diwali", "category": "festival", "festival": "diwali", "palette": "diya-night",
                "event": {"title": "Diwali"}, "screens": {"center": {"layout": "center/darshan-trio"}}}
        self.assertIn("diya", concept.suggest({"diwali", "night"})["motifs"])
        with tempfile.TemporaryDirectory() as d, mock.patch.object(config, "DESIGNS", Path(d)):
            self.assertEqual(concept.status("t-diwali")["status"], "missing")
            p = concept.ensure(spec)
            self.assertIn("#", p.read_text(encoding="utf-8"))  # palette hexes listed for colour reasoning
            self.assertEqual(concept.status("t-diwali")["status"], "draft")
            p.write_text("# Concept\nIntent, colours, motifs, idea, light - all written.\n", encoding="utf-8")
            concept.ensure(spec)  # never overwrites the designer's thinking
            self.assertEqual(concept.status("t-diwali"), {"status": "ready", "todos": 0})


class WindowPlateTest(unittest.TestCase):
    def test_sliver_above_murti_is_ignored_and_murti_pixels_are_untouched(self):
        import tempfile
        from bapsla import plates
        img = np.full((600, 400, 3), 120, np.uint8)
        img[200:560, 120:280] = (200, 150, 100)  # the murti
        mask = np.zeros((600, 400), np.uint8)
        mask[200:560, 120:280] = 255
        mask[20:560, 60:66] = 255  # thin pillar edge picked up by the matting model, reaching far above the crown
        self.assertEqual(plates.measure(mask)[1], 200)
        with tempfile.TemporaryDirectory() as d:
            src, out = Path(d) / "m.png", Path(d) / "p.jpg"
            Image.fromarray(img).save(src)
            info = plates.window_plate(src, mask, 300, 400, 0.8, 0.2, out)
            plate = np.asarray(Image.open(out).convert("RGB")).astype(int)
        self.assertAlmostEqual(info["crown_y"], 80, delta=2)  # scaled from the crown, not the sliver top
        cy, cx = (info["crown_y"] + info["feet_y"]) // 2, 150
        self.assertLess(np.abs(plate[cy - 5:cy + 5, cx - 5:cx + 5] - [200, 150, 100]).max(), 6)
        self.assertLess(plate[40, 10].mean(), 60)  # shrine wall away from the murti recedes into shadow


class RegistryTest(unittest.TestCase):
    def test_every_handler_targets_a_registered_layout(self):
        self.assertTrue(set(layout_ctx._HANDLERS) <= set(config.layouts()))

    def test_every_layout_file_exists(self):
        for lid, lay in config.layouts().items():
            self.assertTrue((config.TEMPLATES / lay["file"]).exists(), lid)


if __name__ == "__main__":
    unittest.main()
