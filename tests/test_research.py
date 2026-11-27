"""Offline tests for curated research links."""
from __future__ import annotations

import tempfile
import unittest
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from bapsla import cli, history, research


class ResearchTest(unittest.TestCase):
    def test_save_search_and_reject_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(research, "DB", Path(tmp) / "research.db"), \
                    patch.object(history, "HISTORY", Path(tmp) / "history"):
                self.assertEqual(research.search(), [])
                research.add("https://example.org/design", "Layout", [" typography ", "typography"], "Stage ideas")
                rows = research.search("TYPOGRAPHY")
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["tags"], ["typography"])
                self.assertEqual(rows[0]["notes"], "Stage ideas")
                self.assertEqual(len(history.read("feedback", action="research-add")), 1)
                with self.assertRaises(ValueError):
                    research.add("https://example.org/design", "Duplicate", [], "")

    def test_invalid_links_do_not_create_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "research.db"
            with patch.object(research, "DB", db):
                for url in ("file:///tmp/x", "https://user:password@example.org/", "not-a-url"):
                    with self.assertRaises(ValueError):
                        research.add(url, "Title", [], "")
                self.assertFalse(db.exists())

    def test_cli_json_add_search_and_duplicate_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(research, "DB", Path(tmp) / "research.db"), \
                    patch.object(history, "HISTORY", Path(tmp) / "history"):
                output = io.StringIO()
                with redirect_stdout(output):
                    code = cli.main(["--json", "research", "add", "https://example.org", "--title", "Example"])
                self.assertEqual(code, 0)
                self.assertEqual(json.loads(output.getvalue())["title"], "Example")
                output = io.StringIO()
                with redirect_stdout(output):
                    code = cli.main(["--json", "research", "search", "example"])
                self.assertEqual(code, 0)
                self.assertEqual(len(json.loads(output.getvalue())), 1)
                output = io.StringIO()
                with redirect_stdout(output):
                    code = cli.main(["--json", "research", "add", "https://example.org", "--title", "Example"])
                self.assertEqual(code, 1)
                self.assertIn("already saved", json.loads(output.getvalue())["error"])
