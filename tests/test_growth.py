"""Evidence selection, date boundaries, reports and the self-contained example."""
import json
import re
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/devgrow/scripts"))
sys.path.insert(0, str(ROOT / "tools"))
from build_demo import build
from journal import LEVELS, new_entry, resolve
from report import markdown, summarize, webpage


def entry(day, topic="等待时间", level="seen", hint="", lesson="区分两个时间点。"):
    return new_entry(topic=topic, day=date.fromisoformat(day), area="ai", scene="客服",
                     lesson=lesson, level=level, next_step=hint,
                     evidence="模拟用户明确自述。" if level != "seen" else "")


def extract(page):
    return json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', page, re.S)[1])


class GrowthTest(unittest.TestCase):
    def test_task_routing(self):
        state = dict(mode="auto", recording=False, entries=[])
        for task, mode in [("work", "light"), ("explain", "deep"), ("decision", "mentor"),
                           ("routine", "focus"), ("urgent", "focus"), ("learn", "light")]:
            self.assertEqual(resolve(state, task)["mode"], mode)

    def test_continue_learning_by_evidence(self):
        state = dict(mode="auto", recording=True, entries=[])
        topic = "等待时间"
        self.assertEqual(resolve(state, "learn", topic=topic)["mode"], "light")
        angles = set()
        for level, mode in zip(LEVELS, ("deep", "deep", "mentor", "mentor")):
            state["entries"].append(entry("2026-01-01", level=level))
            answer = resolve(state, "learn", topic=topic)
            angles.add(answer["angle"])
            self.assertEqual((answer["highest_evidence"], answer["mode"]), (level, mode))
        self.assertEqual(len(angles), 4)
        self.assertEqual(resolve(state, "learn", topic="其他")["mode"], "light")
        state["entries"].append(entry("2026-01-02"))
        self.assertEqual(resolve(state, "learn", topic=topic)["highest_evidence"], "reused")
        self.assertEqual(resolve(state, "learn", mode="light", topic=topic)["mode"], "light")
        state["recording"] = False
        self.assertIsNone(resolve(state, "learn", topic=topic)["highest_evidence"])

    def test_week_crossing_year_and_duplicate_topics(self):
        rows = [entry("2025-12-28", "API", lesson="上周的私人笔记"),
                entry("2025-12-29", "ＡＰＩ", "explained"),
                entry("2025-12-30", "api", "applied"),
                entry("2026-01-01", "api"), entry("2026-01-04", "新方向"),
                entry("2026-01-05", "未来的私人笔记")]
        data = summarize(rows[::-1], date(2026, 1, 1))
        self.assertEqual((data["days"][0], data["days"][-1]), ("2025-12-29", "2026-01-04"))
        self.assertEqual((data["new"], data["topics"], data["applied"]), (1, 2, 1))
        self.assertEqual(data["stages"], dict(seen=1, explained=0, applied=1, reused=0))
        self.assertEqual(data["counts"], [1, 1, 0, 1, 0, 0, 1])
        self.assertEqual(data["progress"][0]["steps"], ["seen", "explained", "applied"])
        self.assertNotIn("私人笔记", webpage(data))
        self.assertNotIn("私人笔记", markdown(data))

    def test_no_regression_or_false_growth(self):
        rows = [entry("2025-12-24", level="reused"), entry("2025-12-30", level="explained")]
        data = summarize(rows, date(2026, 1, 2))
        self.assertEqual(data["progress"], [])
        self.assertEqual(data["applied"], 0)
        self.assertEqual(data["new"], 0)

    def test_recent_suggestions_and_same_week_progress(self):
        rows = [entry("2026-01-01", hint="旧方向"), entry("2026-01-02", level="applied"),
                entry("2026-01-01", "另一个主题", hint="继续")]
        data = summarize(rows, date(2026, 1, 2))
        self.assertEqual(data["next"], [dict(topic="另一个主题", hint="继续")])
        self.assertEqual(data["progress"], [dict(topic="等待时间", steps=["seen", "applied"], prior=False)])

    def test_markup_cannot_break_the_data_block(self):
        payload = '</script><img onerror="alert(1)">[link](file:private)'
        data = summarize([entry("2026-01-02", lesson=payload)], date(2026, 1, 2))
        page = webpage(data)
        self.assertNotIn(payload, page)
        self.assertNotIn("<img onerror", markdown(data))
        self.assertNotIn("[link]", markdown(data))
        self.assertEqual(extract(page)["report"]["entries"][0]["lesson"], payload)
        self.assertEqual(extract(page)["markdown"], markdown(data))

    def test_demo_is_reproducible_and_separate(self):
        artifacts = build()
        for filename, text in artifacts.items():
            self.assertEqual((ROOT / "examples" / filename).read_text(encoding="utf-8"), text)
        data = extract(artifacts["preview.html"])
        self.assertEqual(data["markdown"], artifacts["weekly.md"])
        self.assertEqual(len(data["report"]["entries"]), 7)
        self.assertEqual(len(data["demo"]), 3)
        self.assertEqual(data["report"]["topics"], 5)
        self.assertEqual(data["report"]["applied"], 2)
        self.assertEqual(data["report"]["new"], 3)
        ai = next(c for c in data["demo"] if c["topic"] == "流式输出")
        self.assertEqual([c["mode"] for c in ai["continuation"]], ["light", "deep", "mentor"])
        self.assertIn("虚构", data["markdown"])
