"""Tests for the second wave: categories, cue sheets, content sources, mirroring, QA, history guard."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bapsla import categories, config, content, program, qa  # noqa: E402

FIX = Path(__file__).parent / "fixtures"
H = "hist" + "ory"  # assembled at runtime: the guard must judge real commands, not this test source


def denied(command: str) -> bool:
    payload = json.dumps({"toolName": "bash", "toolArgs": {"command": command}})
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "hooks" / "history_hook.py"), "preToolUse"],
                         input=payload, capture_output=True, text=True, cwd=ROOT,
                         env={"BAPSLA_HOOK_DRYRUN": "1", "PATH": "/usr/bin:/bin"})
    return "deny" in out.stdout


class HistoryGuardTest(unittest.TestCase):
    def test_blocks_only_destructive_commands_on_history(self):
        db = "library/index" + ".db"
        self.assertTrue(denied(f"rm {H}/designs.jsonl"))
        self.assertTrue(denied(f"echo x > {H}/feedback.jsonl"))
        self.assertTrue(denied(f"rm -rf {H}"))
        self.assertTrue(denied(f'sqlite3 {db} "delete from images"'))
        self.assertFalse(denied(f"rm -rf designs/x; tail -1 {H}/designs.jsonl"))
        self.assertFalse(denied(f"echo x >> {H}/feedback.jsonl"))
        self.assertFalse(denied("scripts/bapsla history show"))


class CueSheetTest(unittest.TestCase):
    def test_segments_from_ontime_rundown(self):
        raw = json.loads((ROOT / "reference" / "cuesheet" / "rundown-2026-11-22.json").read_text(encoding="utf-8"))
        segs = program.segments_from_cuesheet(raw, program.programs()["ravi-sabha"]["cuesheet_rules"])
        kinds = [s["kind"] for s in segs]
        self.assertEqual(kinds[0], "opening")
        self.assertIn("lecture", kinds)
        self.assertEqual([s["topic"] for s in segs if s["kind"] == "katha"],
                         ["Hindu Dharma", "Swaminarayan Sampraday", "BAPS"])
        self.assertFalse(any("emcee" in (s["topic"] + s["group"]).lower() and s["topic"] for s in segs))

    def test_clean_title(self):
        self.assertEqual(program._clean_title("Speech- 1: Healing in Harmony"), "Healing in Harmony")
        self.assertEqual(program._clean_title("Sant Katha: Hindu Dharma"), "Hindu Dharma")


class DatesTest(unittest.TestCase):
    def test_next_sabha_date(self):
        self.assertEqual(categories.next_sabha_date(date(2026, 11, 22)), date(2026, 11, 22))  # Sunday
        self.assertEqual(categories.next_sabha_date(date(2026, 11, 21)), date(2026, 11, 21))  # Saturday
        self.assertEqual(categories.next_sabha_date(date(2026, 11, 24)), date(2026, 11, 29))  # Tue -> Sun


class ContentParsersTest(unittest.TestCase):
    def test_kirtan_stanzas_keep_words_and_extract_marks(self):
        text = "માધોજી મેરે તુમ હી એક,\n    પાંઉ ધરનકો ઠેકાનો... \ua836ટેક\nશુભ ગતિ,\n    હાથ... માધો\ua836 ૧"
        st = content.split_stanzas(text)
        self.assertEqual([s["mark"] for s in st], ["ટેક", "૧"])
        self.assertTrue(st[0]["lines"][1]["indent"])
        self.assertEqual(st[0]["lines"][0]["text"], "માધોજી મેરે તુમ હી એક,")

    def test_utsav_calendar_row(self):
        html = ('<time datetime="2026-11-08">8 Nov</time><span class="calendar-gu text_gu" lang="gu">દિવાળી</span>'
                '<span class="calendar-en">Diwali</span></td><td><span class="calendar-gu text_gu" lang="gu">આસો વદ ૩૦'
                '</span><span class="calendar-en">Aso vad 30</span>')
        self.assertEqual(content.parse_utsav_calendar(html),
                         [{"date": "2026-11-08", "name_gu": "દિવાળી", "name_en": "Diwali", "tithi_gu": "આસો વદ ૩૦",
                           "tithi_en": "Aso vad 30"}])

    def test_diksha_parser(self):
        recs = content.parse_diksha_page((FIX / "diksha_page.html").read_text(encoding="utf-8"))
        self.assertEqual(recs[0]["ref"], "Satsang Diksha 1")
        self.assertTrue(recs[0]["text_en"].startswith("May Swaminarayan Bhagwan"))
        self.assertEqual(len(recs[0]["sanskrit_gu"]), 2)


class SpecModelTest(unittest.TestCase):
    def test_sides_share_one_design_and_text_is_minimal(self):
        spec = categories.build("murti", event_date="2026-11-22")
        self.assertEqual(spec["screens"]["right"], {"same_as": "left"})
        self.assertEqual(spec["text_level"], "minimal")

    def test_pravachan_uses_centre_telecast_zone_and_topic_headline(self):
        spec = categories.build("pravachan", title="Hindu Dharma", event_date="2026-11-22")
        self.assertEqual(spec["telecast_shape"], "center")
        self.assertEqual(spec["event"]["title_gu"], "હિન્દુ ધર્મ")  # verified glossary headline, not "પ્રવચન"
        spec = categories.build("pravachan", title="Living with Purpose", event_date="2026-11-22")
        self.assertEqual(spec["event"]["title_gu"], "")  # unknown topic: English only, never machine-translated

    def test_cue_sheet_topics_get_headline_case(self):
        from bapsla.program import _clean_title
        self.assertEqual(_clean_title("Speech- 1: swaminarayan sampraday"), "Swaminarayan Sampraday")
        self.assertEqual(_clean_title("the power of seva"), "The Power of Seva")
        self.assertEqual(_clean_title("BAPS"), "BAPS")

    def test_festivals_use_varied_formats_and_no_drawn_motifs(self):
        centres = {f.get("layouts", {}).get("center") for f in config.festivals().values()}
        self.assertGreaterEqual(len(centres), 4)
        for fid, f in config.festivals().items():
            self.assertEqual(f.get("motifs"), [], fid)


class QaTest(unittest.TestCase):
    def test_centre_zone_luma_measures_only_mid_bottom(self):
        from PIL import Image
        tmp = ROOT / ".cache" / "qa-test.png"
        tmp.parent.mkdir(exist_ok=True)
        im = Image.new("L", (2560, 768), 255)
        im.paste(0, (2560 // 2 - 500, 768 - 380, 2560 // 2 + 500, 768))
        im.save(tmp)
        rel = str(tmp.relative_to(ROOT))
        self.assertLess(qa.band_luma(rel, 48, 60), 0.01)
        self.assertGreater(qa.band_luma(rel, 48), 0.3)


if __name__ == "__main__":
    unittest.main()
