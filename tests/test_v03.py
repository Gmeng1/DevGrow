"""Regression tests for quiet coaching, history-aware recommendations and short reviews."""
import json
import os
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/devgrow/scripts"
sys.path.insert(0, str(SCRIPTS))
from growth import learning_path
from journal import append, new_entry, resolve
from report import growth_markdown, markdown, month_profile, summarize, webpage


def note(day="2026-01-10", topic="Streaming", stage="seen", scene="客服聊天", proof="", hint=""):
    return new_entry(day=date.fromisoformat(day), topic=topic, scene=scene, area="ai", level=stage,
                     lesson="分开测量首段展示和全文完成时间。", evidence=proof, next_step=hint)


def journal(*entries):
    return dict(schema=1, mode="auto", recording=True, entries=list(entries))


class QuietLearning(unittest.TestCase):
    def test_brief_respects_history_switch(self):
        state = journal(note(stage="applied", proof="模拟用户核对了显示时间。"))
        result = resolve(state, "learn", topic="流式传输", brief=True, as_of=date(2026, 1, 31))
        self.assertEqual(result, {"mode": "mentor", "can_log": True, "highest_evidence": "applied"})
        state["recording"] = False
        self.assertIsNone(resolve(state, "learn", topic="Streaming", brief=True)["highest_evidence"])

    def test_auto_first_promotion_and_cross_day_repetition(self):
        state = journal()
        self.assertTrue(append(state, note(), auto="growth")[1])
        self.assertFalse(append(state, note("2026-01-11", "流式输出"), auto="growth")[1])
        new = note("2026-01-12", stage="explained", proof="本人解释了逐字播放的局限。")
        self.assertTrue(append(state, new, auto="growth")[1])
        self.assertFalse(append(state, note("2026-01-13"), auto="growth")[1])
        self.assertEqual(len(state["entries"]), 2)

    def test_new_practice_requires_new_context_and_evidence(self):
        state = journal(note(stage="applied", proof="模拟用户检查了首段可见时间。"))
        same = note("2026-01-11", stage="applied", proof="模拟用户检查了不同浏览器。")
        self.assertFalse(append(state, same, auto="growth")[1])
        other = note("2026-01-12", stage="applied", proof="模拟用户独立测量了首段时间。", scene="文档助手")
        self.assertTrue(append(state, other, auto="growth")[1])
        self.assertFalse(append(state, dict(other, scene="另一场景"), auto="growth")[1])

    def test_correction_must_be_evidenced_and_distinct(self):
        state = journal(note())
        with self.assertRaises(ValueError):
            append(state, note(), auto="correction")
        correction = dict(note("2026-01-11", proof="本人比较了等待时间，修正了对动画的理解。"),
                          lesson="全文生成后播放动画不改善首段等待。")
        self.assertTrue(append(state, correction, auto="correction")[1])
        self.assertFalse(append(state, dict(correction, date="2026-01-12"), auto="correction")[1])

    def test_no_auto_without_consent_or_in_focus(self):
        state = journal()
        state["mode"] = "focus"
        self.assertFalse(append(state, note(), auto="growth")[1])
        state.update(recording=False, mode="auto")
        with self.assertRaises(ValueError):
            append(state, note(), auto="growth")
        with self.assertRaises(ValueError):
            append(state, note(), auto="growth", once=True)
        self.assertTrue(append(state, note(), once=True)[1])
        self.assertFalse(state["recording"])

    def test_unlisted_neighbors_remain_separate(self):
        rows = [note(topic="段落引用"), note(topic="语义分段"), note(topic="噪声", scene="图像整理")]
        plan = learning_path(rows, topic="段落引用")
        self.assertEqual([step["topic"] for step in plan["steps"]], ["段落引用", "语义分段"])
        self.assertEqual(plan["steps"][1]["level"], "seen")


class ReviewTest(unittest.TestCase):
    def test_cross_week_does_not_restart_or_leak(self):
        old = note("2025-12-11", stage="applied", scene="过去私密场景",
                   proof="过去私密证据", hint="过去私密问题")
        current = note(topic="流式传输")
        future = note("2026-01-13", stage="reused", proof="未来私密证据")
        week = summarize([old, current, future], date(2026, 1, 10))
        item = week["profile"]["domains"]["ai"]["topics"][0]
        self.assertEqual((item["level"], item["observed"], item["date"]), ("applied", "seen", None))
        self.assertEqual(week["applied"], 0)
        self.assertEqual(week["profile"]["path"]["level"], "applied")
        self.assertNotEqual(week["profile"]["path"]["steps"][0]["topic"], "流式输出")
        self.assertNotIn("私密", json.dumps(week, ensure_ascii=False) + webpage(week) + markdown(week))
        self.assertIn("message", week["digest"])

    def test_already_applied_neighbor_not_recommended(self):
        old = note("2025-11-23", "TTFT", stage="applied", proof="已验证首词元计时。")
        use = note(stage="applied", proof="已验证首段展示时间。")
        data = summarize([old, use], date(2026, 1, 10))
        self.assertNotIn("首词元延迟", data["digest"]["direction"])
        self.assertEqual(data["profile"]["path"]["steps"][0]["topic"], "请求取消")

    def test_weekly_is_compact_and_prefers_explicit_question(self):
        question = "如何测量首段有用内容何时可见？"
        rows = [note(stage="explained", proof="本人已解释原理。", hint=question),
                note(topic="备用主题", scene="明细只在展开后可见")]
        result = summarize(rows, date(2026, 1, 10))
        text = markdown(result)
        self.assertEqual(text.count(question), 1)
        self.assertLess(len(text), 400)
        self.assertNotIn("备用主题", text)
        self.assertIn("明细只在展开后可见", webpage(result))
        self.assertIn("message", summarize([], date(2026, 1, 10))["digest"])

    def test_monthly_carried_level_visible_without_old_proof(self):
        older = note("2025-12-31", stage="applied", proof="前月的细节")
        future = note("2026-02-01", stage="reused", proof="未来的细节")
        month = month_profile([older, note(), future], "2026-01")
        self.assertEqual(month["as_of"], "2026-01-31")
        self.assertEqual(month["count"], 1)
        self.assertNotIn("细节", json.dumps(month, ensure_ascii=False))
        self.assertIn("已应用", growth_markdown(month))
        self.assertEqual(month_profile([older], "2026-01")["count"], 0)

    def test_month_includes_leap_day_and_in_month_progress(self):
        group = [note("2024-02-01"), note("2024-02-29", stage="applied", proof="本人验证了可见时间。")]
        data = month_profile(group, "2024-02")
        self.assertEqual(data["as_of"], "2024-02-29")
        self.assertIn("接触过 → 已应用", growth_markdown(data))
        self.assertEqual(month_profile(group, "2024-02", area="agent")["count"], 0)
        with self.assertRaises(ValueError):
            month_profile(group, "2024-13")

    def test_cli_v02_compatibility_in_isolation(self):
        with TemporaryDirectory() as temp:
            def invoke(*args, data=None, fails=False):
                proc = subprocess.run([sys.executable, "-B", str(SCRIPTS / "devgrow.py"), "--home", temp, *args],
                                      input=json.dumps(data), capture_output=True, encoding="utf-8",
                                      env={**os.environ, "PYTHONUTF8": "1"}, timeout=10)
                if fails:
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertNotIn("Traceback", proc.stderr)
                    return
                self.assertEqual(proc.returncode, 0, proc.stderr)
                return json.loads(proc.stdout)

            path = Path(temp) / "state.json"
            path.write_text(json.dumps(journal(note())), encoding="utf8")
            before = path.read_bytes()
            self.assertTrue(invoke("resolve", "--brief")["can_log"])
            self.assertEqual(invoke("profile", "--month", "2026-01", "--format", "json")["count"], 1)
            invoke("profile", "--month", "2026-01", "--date", "2026-01-01", fails=True)
            payload = dict(topic="流式输出", area="ai", scene="客服聊天", lesson="再次阅读。")
            self.assertFalse(invoke("record", "--date", "2026-01-17", "--auto", "growth",
                                    "--stdin", data=payload)["created"])
            self.assertEqual(before, path.read_bytes())
            invoke("record", "--once", "--auto", "growth", "--stdin", data=payload, fails=True)
            self.assertEqual(before, path.read_bytes())
