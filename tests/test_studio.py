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


class QualityPipelineTest(unittest.TestCase):
    def test_finishing_never_touches_protected_pixels_even_with_sharpen(self):
        import tempfile
        from bapsla import finishing
        rng = np.random.default_rng(3)
        img = rng.integers(0, 255, (200, 300, 3), dtype=np.uint8)
        with tempfile.TemporaryDirectory() as d:
            png = Path(d) / "s.png"
            Image.fromarray(img).save(png)
            finishing.apply_look(png, "temple-glow", [[100, 50, 80, 90]])
            with Image.open(png) as im:
                out = np.asarray(im.convert("RGB"))
                self.assertTrue(im.info.get("icc_profile"))  # tagged sRGB
        self.assertTrue(np.array_equal(out[50:140, 100:180], img[50:140, 100:180]))
        self.assertFalse(np.array_equal(out[:40], img[:40]))  # the environment was finished

    def test_env_generation_refuses_likenesses_and_starts_unapproved(self):
        import io, tempfile
        from unittest import mock
        from bapsla import genart
        for bad in ("Mahant Swami Maharaj in clouds", "a murti of Ghanshyam", "golden text Jay Swaminarayan",
                    "crowd of devotees"):
            with self.assertRaises(genart.GuardrailError):
                genart.check_prompt("sky", bad)
        with self.assertRaises(genart.GuardrailError):
            genart.check_prompt("portrait", "sunset")
        with self.assertRaises(genart.GuardrailError):
            genart.approve("../../config/mandirs")  # no path traversal through asset ids
        buf = io.BytesIO()
        Image.new("RGB", (64, 48), (20, 30, 90)).save(buf, "PNG")
        with tempfile.TemporaryDirectory() as d, mock.patch.object(genart, "ENV_DIR", Path(d)), \
                mock.patch.object(genart.history, "record"), mock.patch.object(genart, "_faces", return_value=0):
            rec = genart.generate("night-sky", "sky", "deep indigo dusk sky", caller=lambda *a: buf.getvalue())
            self.assertFalse(rec["approved"])
            self.assertNotIn("night-sky", [r["id"] for r in genart.list_assets(approved_only=True)])
            genart.approve("night-sky", by="test")
            self.assertEqual([r["id"] for r in genart.list_assets(approved_only=True)], ["night-sky"])

    def test_resampled_derivative_is_lossless_exact_size_and_keyed_by_source(self):
        import tempfile
        from unittest import mock
        from bapsla import render
        with tempfile.TemporaryDirectory() as d, mock.patch.object(config, "CACHE", Path(d)):
            a, b = Path(d) / "a" / "x.jpg", Path(d) / "b" / "x.jpg"
            for p, c in ((a, (200, 0, 0)), (b, (0, 0, 200))):
                p.parent.mkdir()
                Image.new("RGB", (400, 300), c).save(p)
            ra = render.resample_for_box(a, 400, 300, 200, 150, "cover")  # downscale is prepared too
            rb = render.resample_for_box(b, 400, 300, 200, 150, "cover")
            self.assertNotEqual(ra, rb)  # same stem + size, different source -> different derivative
            self.assertEqual(ra.suffix, ".png")
            with Image.open(ra) as im:
                self.assertEqual(im.size, (200, 150))


class FaithfulnessTest(unittest.TestCase):
    def test_murti_never_shown_smaller_than_guru(self):
        from bapsla import qa
        def scr(mw, gw, fit="cover"):
            return {"position": "center", "slots": {
                "a": {"source": "library", "role": "thakorji", "box": [mw, 600], "fit": fit, "width": 600, "height": 1200},
                "b": {"source": "library", "role": "guru", "box": [gw, 600], "fit": "cover", "width": 800, "height": 1200}}}
        self.assertEqual(qa._murti_scale(scr(500, 460))[0]["level"], "pass")
        self.assertEqual(qa._murti_scale(scr(400, 460))[0]["level"], "fail")
        self.assertEqual(qa._murti_scale(scr(500, 460, fit="contain"))[0]["level"], "fail")  # contain draws it smaller

    def test_real_mandir_silhouette_keeps_the_true_roofline(self):
        from bapsla import mandirs
        mask = np.zeros((100, 60), np.uint8)
        mask[60:, 5:55] = 255          # body
        mask[20:60, 28:32] = 255       # shikhar spire
        mask[80:90, 10:20] = 0         # hole in the facade (doorway) must not cut the silhouette
        sil = mandirs.skyline_from_mask(mask, smooth=1)
        self.assertEqual(int(np.argmax(sil[:, 30] > 0)), 20)  # spire top preserved exactly
        self.assertTrue((sil[60:, 5:55] > 0).all())
        self.assertFalse((sil[:, :5] > 0).any())
        self.assertIn("los-angeles", mandirs.registry())
        with self.assertRaises(KeyError):
            mandirs.get("imaginary-mandir")

    def test_front_view_registration_and_symmetric_white_background_mask(self):
        import json, shutil, tempfile
        from unittest import mock
        from bapsla import mandirs
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "cfg").mkdir()
            shutil.copy(config.CONFIG / "mandirs.json", d / "cfg" / "mandirs.json")
            img = np.full((80, 100, 3), 255, np.uint8)
            img[40:80, 20:80] = (180, 120, 100)   # body
            img[10:40, 45:55] = (180, 120, 100)   # central shikhar
            img[25:40, 24:30] = (180, 120, 100)   # left tower only (photo taken slightly off-axis)
            Image.fromarray(img).save(d / "front.png")
            (d / "m").mkdir()
            keep_other = d / "m" / "los-angeles-front-b1-source.png"
            keep_other.write_bytes(b"x")
            with mock.patch.object(config, "CONFIG", d / "cfg"), mock.patch.object(mandirs, "DIR", d / "m"), \
                    mock.patch("bapsla.history.record"):
                mandirs.registry.cache_clear()
                rec = mandirs.add_view("los-angeles", "front", d / "front.png", symmetric=True, white_bg=True)
                self.assertTrue(json.loads((d / "cfg" / "mandirs.json").read_text())["mandirs"]["los-angeles"]
                                ["views"]["front"]["symmetric"])
                m = mandirs._view_mask("los-angeles", "front", d / "front.png")
                with self.assertRaises(KeyError):
                    mandirs.photo("los-angeles", "rear")
                self.assertTrue(keep_other.exists())  # registering "front" never deletes another view's files
            mandirs.registry.cache_clear()
        self.assertEqual(rec["background"], "white")
        self.assertTrue((m[45:80, 20:80] > 0).all())
        self.assertEqual(bool(m[30, 27]), bool(m[30, 72]))  # mirror-averaged about the building axis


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
        # the whole murti interior (crown to feet, inset 3 px) is restored exactly, despite shadows / mist / grain
        ys, xs = np.nonzero(np.abs(plate - [200, 150, 100]).max(axis=2) <= 30)  # where the murti landed
        self.assertAlmostEqual(ys.min(), info["crown_y"], delta=2)
        inner = plate[ys.min() + 3:ys.max() - 3, xs.min() + 3:xs.max() - 3]
        self.assertLessEqual(np.abs(inner - [200, 150, 100]).max(), 1)
        self.assertLess(plate[40, 10].mean(), 60)  # shrine wall away from the murti recedes into shadow


class RegistryTest(unittest.TestCase):
    def test_every_handler_targets_a_registered_layout(self):
        self.assertTrue(set(layout_ctx._HANDLERS) <= set(config.layouts()))

    def test_every_layout_file_exists(self):
        for lid, lay in config.layouts().items():
            self.assertTrue((config.TEMPLATES / lay["file"]).exists(), lid)


if __name__ == "__main__":
    unittest.main()
