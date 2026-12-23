"""Small local journal. Only opt-in mutations create files."""
from __future__ import annotations

import json
import os
import re
import secrets
import tempfile
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from concepts import SCENARIOS, SPECIALISTS, canonical, suggestion, topic_key

MODES = ("auto", "focus", "light", "deep", "mentor")
TASKS = {
    "routine": "focus", "urgent": "focus", "work": "light",
    "explain": "deep", "decision": "mentor", "learn": "light",
}
AREAS = {"engineering": "工程设计", "ai": "AI 应用", "agent": "智能体",
         "data": "数据分析", "product": "需求发现", "business": "商业判断"}
LEVELS = {"seen": "接触过", "explained": "能解释", "applied": "已应用", "reused": "已迁移"}
RANK = {k: i for i, k in enumerate(LEVELS)}
ANGLE = {
    None: "用现象讲清一个新概念和一个验收信号。",
    "seen": "用具体反例讲清这个概念何时不适用。",
    "explained": "给出在本次任务中应用它的条件和验证方法。",
    "applied": "换一个场景，比较相同做法在不同约束下的代价。",
    "reused": "跳过已熟悉的定义，只补充会改变原判断的新证据。",
}
LIMITS = {"topic": 56, "scene": 90, "lesson": 240, "evidence": 180, "next": 140}
# Conservative tripwires, not a substitute for human review.
SENSITIVE = re.compile(
    r"https?://|/Users/|/home/|[A-Z]:\\|\S+@\S+\.\S+|"
    r"(?:password|secret|token|api[_-]?key)\s*[:=]|bearer\s+\S+|"
    r"(?:sk-|ghp_|github_pat_)[\w-]{10,}|-----BEGIN .*PRIVATE KEY|"
    r"(?<!\d)1[3-9]\d{9}(?!\d)|(?<!\d)\d{15,19}(?!\d)", re.I,
)


def iso_day(value: str) -> date:
    try:
        result = date.fromisoformat(value)
        if result.isoformat() == value:
            return result
    except (TypeError, ValueError):
        pass
    raise ValueError("请使用有效的 YYYY-MM-DD 日期。")


def check_entry(row: dict) -> None:
    if not isinstance(row, dict) or set(row) != set(LIMITS) | {"id", "date", "area", "level"}:
        raise ValueError("记录字段不符合当前格式。")
    if not all(isinstance(v, str) for v in row.values()):
        raise ValueError("记录字段应为文本。")
    iso_day(row["date"])
    if not re.fullmatch("[0-9a-f]{10}", row["id"]):
        raise ValueError("记录编号无效。")
    if row["area"] not in AREAS or row["level"] not in LEVELS:
        raise ValueError("未知的学习领域或记录阶段。")
    for key, limit in LIMITS.items():
        text = row[key]
        if not text.strip() and key not in ("evidence", "next"):
            raise ValueError(f"{key} 不能为空。")
        if len(text) > limit or not text.isprintable() and text:
            raise ValueError(f"{key} 需要单行纯文本，最多 {limit} 字。")
        if SENSITIVE.search(text):
            raise ValueError(f"{key} 疑似包含敏感内容，请改用脱敏摘要。")
    if row["level"] != "seen" and not row["evidence"].strip():
        raise ValueError("进阶记录必须有使用者本人的证据，没有证据请保留 seen。")


def new_entry(*, topic, scene, lesson, area, day, level="seen", evidence="", next_step=""):
    entry = dict(id=secrets.token_hex(5), date=day.isoformat(), area=area, level=level,
                 topic=canonical(topic), scene=scene.strip(), lesson=lesson.strip(),
                 evidence=evidence.strip(), next=next_step.strip())
    check_entry(entry)
    return entry


def validate(state: dict) -> None:
    if (not isinstance(state, dict) or set(state) != {"schema", "mode", "recording", "entries"}
            or type(state["schema"]) is not int or state["schema"] != 1 or state["mode"] not in MODES
            or type(state["recording"]) is not bool or not isinstance(state["entries"], list)):
        raise ValueError("本地记录格式或版本不兼容，已停止，原文件保持不变。")
    ids = set()
    for row in state["entries"]:
        check_entry(row)
        if row["id"] in ids:
            raise ValueError("存在重复编号，请检查本地文件。")
        ids.add(row["id"])


def read(home: Path) -> dict:
    location = home / "state.json"
    if location.is_symlink():
        raise ValueError("不读取符号链接的记录文件。")
    if not location.exists():
        return {"schema": 1, "mode": "auto", "recording": False, "entries": []}
    try:
        state = json.loads(location.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError("本地记录无法解析，请先检查备份。原文件未改动。") from exc
    validate(state)
    return state


@contextmanager
def edit(home: Path):
    """Serialize writers and replace the state only after successful validation."""
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = home / ".write.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise ValueError("记录正在写入，请稍后重试。如曾异常退出，请先检查 .write.lock。") from exc
    os.close(fd)
    try:
        state = read(home)
        before = json.dumps(state, ensure_ascii=False)
        yield state
        validate(state)
        if json.dumps(state, ensure_ascii=False) != before:
            fd, path = tempfile.mkstemp(dir=home, prefix=".state-")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    json.dump(state, stream, ensure_ascii=False, indent=2)
                    stream.write("\n")
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(path, home / "state.json")
            finally:
                Path(path).unlink(missing_ok=True)
    finally:
        lock.unlink(missing_ok=True)


def append(state: dict, row: dict, *, once=False, auto=None) -> tuple[str | None, bool]:
    if auto and (once or auto not in {"growth", "correction"}):
        raise ValueError("自动记录与单次授权不能混用。")
    if not (once or state["recording"]):
        raise ValueError("持续记录未开启。仅在明确同意保存本条时使用 --once。")
    check_entry(row)
    if auto:
        if state["mode"] == "focus":
            return None, False
        if auto == "correction" and not row["evidence"].strip():
            raise ValueError("纠偏需要本人提供的新证据。")
        prior = [r for r in matching(state, row["topic"]) if r["date"] <= row["date"]]
        if prior:
            level = max(RANK[r["level"]] for r in prior)
            rank = RANK[row["level"]]
            repeated = any(topic_key(r["evidence"]) == topic_key(row["evidence"]) for r in prior)
            new_scene = all(topic_key(r["scene"]) != topic_key(row["scene"]) for r in prior
                            if RANK[r["level"]] >= RANK["applied"])
            if auto == "correction":
                if repeated or any(topic_key(r["lesson"]) == topic_key(row["lesson"]) for r in prior):
                    return None, False
            elif rank <= level and not (rank >= RANK["applied"] and new_scene and not repeated):
                return None, False
    for old in state["entries"]:
        if all((topic_key(old[k]) == topic_key(v) if k == "topic" else old[k] == v)
               for k, v in row.items() if k != "id"):
            return old["id"], False
    state["entries"].append(row)
    return row["id"], True


def matching(state: dict, topic: str | None) -> list:
    rows = state["entries"]
    if topic:
        rows = [r for r in rows if topic_key(r["topic"]) == topic_key(topic)]
    return sorted(rows, key=lambda r: r["date"])


def strongest(rows: list) -> dict:
    """Highest observed stage per canonical topic. Last observation breaks ties."""
    best = {}
    for row in rows:
        key = topic_key(row["topic"])
        if key not in best or (RANK[row["level"]], row["date"]) >= (RANK[best[key]["level"]], best[key]["date"]):
            best[key] = row
    return best


def resolve(state: dict, task: str, mode=None, topic=None, *, scenario=None, scope=None, as_of=None, brief=False) -> dict:
    """Turn intent wins. Use history only with standing consent. Never execute another skill here."""
    choice = mode or state["mode"]
    if mode is None and task in ("routine", "urgent"):
        choice = "focus"
    auto = choice == "auto"
    if auto:
        choice = TASKS[task]
    if choice == "focus":
        result = dict(mode=choice, can_log=False, highest_evidence=None)
        return result if brief else dict(result, angle="", insight=None, specialist=None)
    records = {}
    if state["recording"]:
        cutoff = (as_of or date.today()).isoformat()
        records = strongest([row for row in state["entries"] if row["date"] <= cutoff])

    def evidence(name):
        return records.get(topic_key(name), {}).get("level")

    subject = canonical(topic) if topic else None
    if not subject and scenario:
        candidates = SCENARIOS[scenario]
        # Keep the most relevant concern until it has actually been used.
        subject = next((c for c in candidates if evidence(c) not in ("applied", "reused")), candidates[0])
    best = evidence(subject) if subject else None
    if auto and task == "learn" and best:
        choice = "mentor" if RANK[best] >= RANK["applied"] else "deep"
    result = dict(mode=choice, can_log=state["recording"] and state["mode"] != "focus", highest_evidence=best)
    if brief:
        return result
    return dict(result, angle=ANGLE[best],
                insight=suggestion(subject, best) if subject else None,
                specialist=SPECIALISTS.get(scope))
