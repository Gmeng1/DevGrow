"""End-to-end tests. All state is confined to a separate temporary directory."""
import json
import os
import stat
import subprocess
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "skills/devgrow/scripts/devgrow.py"
EXAMPLE = dict(topic="流式输出", area="ai", scene="首段可见", lesson="对比首段和全文完成时间。")


class CliTest(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.base = Path(work.name)
        self.home = self.base / "notes"
        self.state = self.home / "state.json"

    def invoke(self, *args, payload=None, fails=False, raw=False):
        proc = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *args],
            input=json.dumps(payload, ensure_ascii=False) if payload is not None else "",
            cwd=self.base, env={**os.environ, "DEVGROW_HOME": str(self.home), "PYTHONUTF8": "1"},
            capture_output=True, encoding="utf-8", timeout=15,
        )
        if fails:
            self.assertNotEqual(proc.returncode, 0)
            self.assertNotIn("Traceback", proc.stderr)
            return proc.stderr
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout if raw else json.loads(proc.stdout)

    def test_read_only_without_consent(self):
        self.assertEqual(self.invoke("status"), dict(mode="auto", recording=False, count=0))
        self.assertEqual(self.invoke("history"), [])
        self.assertFalse(self.invoke("resolve")["can_log"])
        self.assertIn("本周没有记录", self.invoke("weekly", raw=True))
        self.assertIn("关闭", self.invoke("record", "--stdin", payload=EXAMPLE, fails=True))
        self.assertFalse(self.home.exists())

    def test_one_off_deduplicates_and_stays_private(self):
        first = self.invoke("record", "--stdin", "--once", payload=EXAMPLE)
        self.assertTrue(first["created"])
        again = self.invoke("record", "--once", "--area", "ai", "--topic", " 流式输出 ",
                            "--scene", EXAMPLE["scene"], "--lesson", EXAMPLE["lesson"])
        self.assertEqual(again, dict(id=first["id"], created=False))
        self.assertFalse(self.invoke("status")["recording"])
        self.assertIsNone(self.invoke("resolve", "--topic", EXAMPLE["topic"])["highest_evidence"])
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(self.state.stat().st_mode), 0o600)

    def test_continuous_logging_and_topic_lookup(self):
        self.invoke("settings", "--recording", "on")
        self.invoke("record", "--stdin", payload=dict(EXAMPLE, topic="ＡＩ  输出"))
        self.assertEqual(len(self.invoke("history", "--topic", "ai 输出")), 1)
        self.assertEqual(self.invoke("resolve", "--topic", "ai 输出")["highest_evidence"], "seen")
        self.assertEqual(self.invoke("history", "--topic", "权限"), [])
        self.invoke("settings", "--recording", "off")
        self.invoke("record", "--stdin", payload=EXAMPLE, fails=True)
        self.assertEqual(self.invoke("status")["count"], 1)

    def test_advanced_level_requires_evidence(self):
        for level in ("explained", "applied", "reused"):
            msg = self.invoke("record", "--once", "--stdin", payload=dict(EXAMPLE, level=level), fails=True)
            self.assertIn("证据", msg)
        self.assertFalse(self.state.exists())

    def test_stdin_rejects_unexpected_fields_or_types(self):
        for bad in (dict(EXAMPLE, recording=True), dict(EXAMPLE, lesson=[]), {}, dict(EXAMPLE, once="1")):
            self.invoke("record", "--stdin", "--once", payload=bad, fails=True)
        self.invoke("record", "--stdin", "--once", "--area", "data", payload=EXAMPLE, fails=True)
        self.assertFalse(self.state.exists())

    def test_sensitive_text_and_malformed_input(self):
        for text in ("https://example.org", "name@example.org", "token=example", "a\nb", " ", "甲" * 241):
            self.invoke("record", "--once", "--stdin", payload=dict(EXAMPLE, lesson=text), fails=True)
        self.invoke("record", "--once", "--date", "2025-02-29", "--stdin", payload=EXAMPLE, fails=True)
        self.assertFalse(self.home.exists())

    def test_delete_only_exact_id(self):
        first = self.invoke("record", "--once", "--stdin", payload=EXAMPLE)["id"]
        second = self.invoke("record", "--once", "--stdin", payload=dict(EXAMPLE, topic="超时"))["id"]
        self.invoke("forget", first[:6], fails=True)
        self.assertEqual(len(self.invoke("history")), 2)
        self.invoke("forget", first)
        self.assertEqual([r["id"] for r in self.invoke("history")], [second])

    def test_corrupt_state_not_overwritten(self):
        self.home.mkdir()
        for bad in ("{", '{"schema":999}', '{"schema":true,"mode":"auto","recording":false,"entries":[]}'):
            self.state.write_text(bad, encoding="utf-8")
            self.invoke("settings", "--mode", "light", fails=True)
            self.assertEqual(self.state.read_text(encoding="utf-8"), bad)
            self.assertFalse((self.home / ".write.lock").exists())

    def test_busy_writer_does_not_take_lock(self):
        self.home.mkdir()
        lock = self.home / ".write.lock"
        lock.touch()
        self.invoke("settings", "--recording", "on", fails=True)
        self.assertTrue(lock.exists())
        self.assertFalse(self.state.exists())

    def test_mode_override_never_changes_preference(self):
        self.invoke("settings", "--mode", "deep", "--recording", "on")
        self.assertEqual(self.invoke("resolve", "--task", "work")["mode"], "deep")
        urgent = self.invoke("resolve", "--task", "urgent")
        self.assertEqual((urgent["mode"], urgent["can_log"]), ("focus", False))
        self.assertEqual(self.invoke("resolve", "--mode", "mentor")["mode"], "mentor")
        self.assertEqual(self.invoke("status")["mode"], "deep")

    def test_weekly_last_and_new_file_only(self):
        last = self.invoke("weekly", "--last", "--format", "json")
        self.assertEqual(last["days"][0], (date.today() - timedelta(days=date.today().weekday()+7)).isoformat())
        output = self.base / "week.html"
        self.invoke("weekly", "--format", "html", "--out", output)
        self.assertIn('"demo": null', output.read_text(encoding="utf-8"))
        original = output.read_bytes()
        self.invoke("weekly", "--out", output, fails=True)
        self.assertEqual(output.read_bytes(), original)
        self.home.mkdir()
        self.invoke("weekly", "--out", self.state, fails=True)
        self.assertFalse(self.state.exists())

    def test_explicit_home_wins(self):
        target = self.base / "other"
        self.invoke("--home", target, "record", "--once", "--stdin", payload=EXAMPLE)
        self.assertTrue((target / "state.json").exists())
        self.assertFalse(self.home.exists())
