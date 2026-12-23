"""Public v0.2 behavior. Synthetic records only, including an unmodified v0.1 file."""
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
from concepts import SCENARIOS, TOPICS, canonical, topic_key
from growth import learning_path, profile
from journal import AREAS, append, new_entry, resolve
from report import growth_markdown, markdown, summarize, webpage


def row(topic="流式输出", level="seen", day="2026-01-01", area="ai", hint=""):
    return new_entry(day=date.fromisoformat(day), area=area, topic=topic,
                     scene="首段等待", lesson="分开记录可读和完成时间。", level=level,
                     evidence="模拟使用者自述，已比较两个计时点。" if level != "seen" else "", next_step=hint)


def state(*entries, on=True):
    return dict(schema=1, mode="auto", entries=list(entries), recording=on)


class MentorTest(unittest.TestCase):
    def test_index_and_all_edges(self):
        self.assertEqual({c.area for c in TOPICS.values()}, set(AREAS))
        for name, concept in TOPICS.items():
            self.assertTrue(set(concept.related) <= TOPICS.keys())
            self.assertNotIn(name, concept.related)
            for term in concept.aliases:
                self.assertEqual(canonical(term), name)
        for scenario in SCENARIOS:
            self.assertTrue(set(SCENARIOS[scenario]) <= TOPICS.keys())
            case = resolve(state(), "work", scenario=scenario)
            self.assertTrue(case["insight"]["why"] and case["insight"]["signal"])

    def test_related_is_not_equivalent(self):
        self.assertEqual(canonical("  ＳｔＲｅＡｍＩｎｇ "), canonical("流式传输"))
        self.assertEqual(canonical("Tool  CALLING"), "工具调用")
        self.assertEqual(len({topic_key(t) for t in ("流式输出", "SSE", "TTFT", "WebSocket", "streaming media")}), 5)
        self.assertEqual(canonical("取消请求"), "请求取消")
        self.assertNotEqual(canonical("AbortController"), "请求取消")

    def test_one_blind_spot_respects_consent_and_known_evidence(self):
        s = state(row(level="applied"))
        self.assertEqual(resolve(s, "work", scenario="chat")["insight"]["topic"], "请求取消")
        explicit = resolve(s, "learn", topic="Streaming", scenario="chat")
        self.assertEqual((explicit["mode"], explicit["highest_evidence"]), ("mentor", "applied"))
        s["recording"] = False
        self.assertEqual(resolve(s, "work", scenario="chat")["insight"]["topic"], "流式输出")
        self.assertIsNone(resolve(s, "learn", topic="Streaming")["highest_evidence"])

    def test_specialist_selection_is_scoped_and_focus_suppresses_it(self):
        expected = {"architecture": "architecture-designer", "dashboard": "metrics-dashboard",
                    "feature-review": "identify-assumptions-existing"}
        for scope, name in expected.items():
            self.assertEqual(resolve(state(), "decision", scope=scope)["specialist"], name)
        self.assertIsNone(resolve(state(), "decision", scenario="feature")["specialist"])
        urgent = resolve(state(), "urgent", scenario="metrics", scope="dashboard")
        self.assertIsNone(urgent["insight"])
        self.assertIsNone(urgent["specialist"])
        self.assertFalse(urgent["can_log"])

    def test_alias_dedup_preserves_historical_text(self):
        old = dict(row(), topic="Streaming")
        other = row("流式传输")
        s = state(old)
        self.assertEqual(append(s, other), (old["id"], False))
        self.assertEqual(old["topic"], "Streaming")
        self.assertEqual(len(s["entries"]), 1)

    def test_alias_progress_and_weekly_privacy(self):
        old = dict(row(day="2025-12-26"), topic="STREAMING", lesson="过去的私人记录")
        data = summarize([old, row("流式传输", "applied"), row("TTFT")], date(2026, 1, 1))
        self.assertEqual((data["topics"], data["new"]), (2, 1))
        self.assertEqual(data["progress"][0]["steps"], ["seen", "applied"])
        self.assertNotIn("过去的私人记录", webpage(data))
        self.assertNotIn("过去的私人记录", markdown(data))
        self.assertEqual(data["profile"]["count"], 2)

    def test_areas_retain_individual_stages(self):
        rows = [row(), row("Streaming", "applied"), row("TTFT"), row("工具权限", area="agent")]
        summary = profile(rows)
        self.assertEqual(set(summary["domains"]), set(AREAS))
        self.assertEqual(len(summary["domains"]["ai"]["topics"]), 2)
        self.assertEqual(summary["domains"]["ai"]["applied"], 1)
        self.assertEqual(summary["domains"]["agent"]["applied"], 0)
        self.assertIsNone(summary["domains"]["business"]["path"])
        self.assertEqual(set(profile(rows, area="agent")["domains"]), {"agent"})

    def test_route_changes_with_practice(self):
        early = learning_path([row()], topic="Streaming")
        self.assertEqual(early["steps"][0]["topic"], "流式输出")
        practiced = learning_path([row(level="applied"), row("TTFT", "applied")], topic="流式传输")
        self.assertEqual(practiced["steps"][0]["topic"], "请求取消")
        self.assertLessEqual(len(practiced["steps"]), 3)
        self.assertEqual(practiced["steps"][0]["level"], None)
        self.assertTrue(all(TOPICS[s["topic"]].area == "ai"
                            for s in learning_path([row()], area="ai")["steps"]))

    def test_path_uses_explicit_follow_up_first(self):
        plan = learning_path([row(level="applied", hint="如何验证缓冲发生在哪一层？")])
        self.assertEqual(plan["steps"][0]["topic"], "流式输出")
        self.assertIn("缓冲", plan["steps"][0]["hint"])
        self.assertEqual(learning_path([row("TTFT"), row("工具调用", area="agent")])["anchor"], "工具调用")

    def test_no_evidence_is_not_a_grade(self):
        self.assertEqual(learning_path([])["steps"], [])
        self.assertTrue(all(not d["topics"] for d in profile([])["domains"].values()))
        self.assertIsNone(learning_path([], area="data")["level"])
        custom = learning_path([], topic="未收录的自定义主题")
        self.assertEqual(len(custom["steps"]), 1)
        self.assertIsNone(custom["steps"][0]["level"])

    def test_evidence_time_and_untrusted_notes(self):
        current = resolve(state(row(level="applied", day="2030-01-01")), "learn",
                          topic="Streaming", as_of=date(2026, 5, 1))
        self.assertIsNone(current["highest_evidence"])
        sample = profile([row("<b>未知主题</b>", hint="[malicious](file:private)")])
        text = growth_markdown(dict(sample, as_of="2026-01-01"))
        self.assertNotIn("<b>", text)
        self.assertNotIn("[malicious]", text)


class UpgradeCliTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "state.json"

    def cli(self, *args):
        proc = subprocess.run([sys.executable, "-B", str(SCRIPTS / "devgrow.py"), "--home",
                               str(self.root), *args], cwd=self.root,
                              env={**os.environ, "PYTHONUTF8": "1"}, encoding="utf-8", capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_legacy_file_is_readable_without_rewrite(self):
        original = dict(row(level="applied"), topic="Streaming")
        legacy = state(original, row("工具权限", area="agent", day="2031-01-01"))
        self.path.write_text(json.dumps(legacy), encoding="utf-8")
        before = self.path.read_bytes()
        self.assertEqual(self.cli("history", "--topic", "流式传输")[0]["id"], original["id"])
        self.assertEqual(self.cli("resolve", "--task", "learn", "--topic", "流式输出")["mode"], "mentor")
        self.assertEqual(self.cli("profile", "--format", "json", "--date", "2026-01-20")["count"], 1)
        path = self.cli("path", "--format", "json", "--topic", "Streaming", "--date", "2026-01-20")
        self.assertEqual(path["anchor"], "流式输出")
        self.assertEqual(self.path.read_bytes(), before)

    def test_readonly_tools_never_create_a_journal(self):
        self.assertEqual(self.cli("profile", "--format", "json")["count"], 0)
        self.assertTrue(self.cli("path", "--area", "agent", "--format", "json")["steps"])
        self.assertEqual(self.cli("resolve", "--task", "decision", "--scope", "architecture")["specialist"],
                         "architecture-designer")
        self.assertEqual(list(self.root.iterdir()), [])
