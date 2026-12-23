"""Build both report formats from the same dated, evidence-backed snapshot."""
from __future__ import annotations

import calendar
import html
import json
import re
from datetime import date, timedelta
from pathlib import Path

from concepts import TOPICS, canonical, reflection, topic_key
from growth import learning_path, profile
from journal import AREAS, LEVELS, RANK, iso_day, strongest


def period(entries, start, end):
    prior, rows = {}, []
    for entry in sorted(entries, key=lambda e: e["date"]):
        key = topic_key(entry["topic"])
        if entry["date"] < start:
            if key not in prior or RANK[entry["level"]] > RANK[prior[key]]:
                prior[key] = entry["level"]
        elif entry["date"] <= end:
            rows.append(dict(entry, topic=canonical(entry["topic"])))
    return prior, rows


def month_profile(entries, month, *, area=None):
    first = iso_day(month + "-01")
    last = first.replace(day=calendar.monthrange(first.year, first.month)[1])
    before, current = period([r for r in entries if not area or r["area"] == area],
                             first.isoformat(), last.isoformat())
    data = profile(current, area=area, baseline=before)
    first_seen = {}
    for row in current:
        first_seen.setdefault((row["area"], topic_key(row["topic"])), row["level"])
    for key, group in data["domains"].items():
        for item in group["topics"]:
            item["start"] = item["previous"] or first_seen[(key, topic_key(item["topic"]))]
    return dict(data, month=month, as_of=last.isoformat())


def digest(rows, prior):
    """One evidenced decision, one better question, one next direction."""
    if not rows:
        return {"message": "本周没有记录。"}
    changed = [r for r in rows if RANK[r["level"]] > RANK.get(prior.get(topic_key(r["topic"])), -1)]
    candidates = [r for r in rows if r["evidence"]]
    if not changed and not candidates:
        return {"message": "本周只重温了已有主题，没有新的实践证据。"}
    improved = {r["id"] for r in changed}
    row = max(changed + candidates, key=lambda r: (RANK[r["level"]], r["id"] in improved, r["date"]))
    name = row["topic"]
    best_before = prior.get(topic_key(name))
    if not best_before:
        best_before = next(r["level"] for r in rows if topic_key(r["topic"]) == topic_key(name))
    if RANK[row["level"]] > RANK[best_before]:
        headline = f"{name} · {LEVELS[best_before]} → {LEVELS[row['level']]}"
    elif row["level"] == "seen":
        headline = f"本周接触了{name}" if not row["evidence"] else f"重新看待{name}"
    else:
        action = {"explained": "解释", "applied": "应用", "reused": "迁移"}[row["level"]]
        headline = f"{name} · 本周的{action}证据"
    idea = reflection(row)
    path = learning_path(rows, topic=name, baseline=prior)
    step = path["steps"][0]
    if step["topic"] == name and step["hint"] == idea["question"] and len(path["steps"]) > 1:
        step = path["steps"][1]
    direction = step["signal"]
    if step["topic"] != name:
        direction = step["topic"] + " · " + direction
    elif step["hint"] and step["hint"] != idea["question"]:
        direction = step["hint"]
    elif step["level"] in ("applied", "reused"):
        direction = "下次遇到相似需求，先找出一个会让这次判断失效的条件。"
    return dict(headline=headline, evidence=row["evidence"] or row["lesson"], **idea, direction=direction)


def summarize(entries: list, day: date) -> dict:
    start = day - timedelta(days=day.weekday())
    days = [(start + timedelta(days=i)).isoformat() for i in range(7)]
    previous, rows = period(entries, days[0], days[-1])
    topics = {}
    for entry in rows:
        topics.setdefault(topic_key(entry["topic"]), []).append(entry)
    best = strongest(rows).values()
    progress = []
    for key, group in topics.items():
        # Carry only the baseline stage into the report, never prior private notes.
        steps = [previous[key]] if key in previous else []
        for row in group:
            if not steps or RANK[row["level"]] > RANK[steps[-1]]:
                steps.append(row["level"])
        if len(steps) > 1:
            progress.append(dict(topic=group[-1]["topic"], steps=steps, prior=key in previous))
    counts = [sum(r["date"] == d for r in rows) for d in days]
    # Only carry forward the most recent explicit suggestion for a topic.
    suggestions = [group[-1] for group in topics.values() if group[-1]["next"]]
    suggestions.sort(key=lambda r: r["date"], reverse=True)
    return dict(days=days, counts=counts, entries=rows, topics=len(topics),
                new=len(topics.keys() - previous.keys()), progress=progress, profile=profile(rows, baseline=previous),
                digest=digest(rows, previous),
                applied=sum(RANK[r["level"]] >= 2 for r in best),
                stages={k: sum(r["level"] == k for r in best) for k in LEVELS},
                next=[dict(topic=r["topic"], hint=r["next"]) for r in suggestions[:3]])


def escape(text: str) -> str:
    return re.sub(r"([\\*_\x60\[\]{}#!|~$])", r"\\\1", html.escape(text, quote=False))


def markdown(data: dict, demo=False) -> str:
    start, end = data["days"][0], data["days"][-1]
    lines = ["# DevGrow · 每周成长报告", "", f"{start} 至 {end}"]
    if demo:
        lines += ["", "> 示例周报。所有经历和证据均为虚构。"]
    card = data["digest"]
    if "message" in card:
        return "\n".join(lines + ["", card["message"], ""])
    lines += ["", "## " + escape(card["headline"]), "", escape(card["evidence"]),
              "", "## 下次可以这样问", "", escape(card["method"]),
              "", "> " + escape(card["question"]), "", "## 再往前一步", "", escape(card["direction"]), ""]
    return "\n".join(lines)


def domain_lines(summary):
    lines = []
    for key, group in summary["domains"].items():
        topics = "、".join(f"{escape(item['topic'])}（{LEVELS[item['level']]}）" for item in group["topics"])
        lines.append(f"- **{AREAS[key]}**　{topics or '暂无记录'}")
    return lines + ["", "按领域列出各主题的最高记录阶段。缺少记录不能说明能力不足。", ""]


def path_lines(plan):
    if not plan["anchor"]:
        return [plan["reason"], ""]
    origin = LEVELS.get(plan["level"], "暂无记录")
    lines = [f"{plan['reason']} · **{escape(plan['anchor'])}**（{origin}）", ""]
    for i, step in enumerate(plan["steps"], 1):
        lines += [f"{i}. **{escape(step['topic'])}** · {step['goal']}　{step['why']} {step['signal']}"]
        if step["hint"]:
            lines += [f"   - 已记下的问题　{escape(step['hint'])}"]
    return lines + [""]


def growth_markdown(data):
    if "month" in data:
        lines = ["# DevGrow · " + data["month"] + " 月度回顾", ""]
        if not data["count"]:
            return "\n".join(lines + ["这个月没有记录。", ""])
        for key, group in data["domains"].items():
            for item in group["topics"]:
                before, level = item["start"], item["level"]
                label = LEVELS[level]
                if before and before != level:
                    label = LEVELS[before] + " → " + label
                elif item["previous"]:
                    label += "，沿用既有阶段"
                else:
                    label += "，首次记录"
                lines.append(f"- {AREAS[key]} · **{escape(item['topic'])}**　{label}")
        return "\n".join(lines + ["", "仅列出本月有记录的主题，阶段取截至月末的最高证据。", ""])
    lines = ["# DevGrow · " + ("能力画像" if "domains" in data else "学习路径"),
             "", "截至 " + data["as_of"], ""]
    if "domains" in data:
        lines += domain_lines(data) + ["## 建议的学习路径", ""]
    return "\n".join(lines + path_lines(data.get("path", data))) + "\n"


def webpage(data: dict, examples=None, monthly=None) -> str:
    # An HTML file contains this week's notes for the optional list, never the full profile.
    snapshot = {k: data[k] for k in ("days", "entries", "topics", "applied", "new", "digest")}
    names = {row["topic"] for row in data["entries"]}
    aliases = {name: item.aliases for name, item in TOPICS.items() if name in names}
    payload = {"report": snapshot, "aliases": aliases, "areas": AREAS, "levels": LEVELS,
               "demo": examples, "month": monthly if examples else None,
               "markdown": markdown(data, demo=bool(examples))}
    # Encode even the JSON script element's closing delimiter. Render all user text with textContent.
    safe = json.dumps(payload, ensure_ascii=False).replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    template = Path(__file__).resolve().parents[1] / "assets" / "report.html"
    return template.read_text(encoding="utf-8").replace("__DEVGROW_DATA__", safe)
