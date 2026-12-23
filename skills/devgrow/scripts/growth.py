"""Evidence summaries. Periods may carry in prior levels but never prior note text."""
from __future__ import annotations

from concepts import TOPICS, canonical, normalized, suggestion, topic_key
from journal import AREAS, LEVELS, RANK, strongest

GOALS = {None: "认识现象", "seen": "能解释原因", "explained": "找到应用条件",
         "applied": "迁移到另一个场景", "reused": "识别原判断的边界"}


def higher(left, right):
    return max((left, right), key=lambda level: RANK.get(level, -1))


def learning_path(rows: list, *, topic=None, area=None, baseline=None) -> dict:
    selected = sorted((r for r in rows if not area or r["area"] == area), key=lambda r: r["date"])
    best = strongest(selected)
    latest = {topic_key(r["topic"]): r for r in selected}
    prior = baseline or {}

    def stage(name):
        key = topic_key(name)
        return higher(best.get(key, {}).get("level"), prior.get(key))

    if topic:
        anchor = canonical(topic)
        reason = "按指定主题继续"
    elif selected:
        recent = next((r for r in reversed(selected) if RANK[stage(r["topic"])] < RANK["applied"]), None)
        anchor = canonical((recent or selected[-1])["topic"])
        reason = "近期还有一个判断可以验证" if recent else "从最近的经验延伸"
    elif area:
        anchor = next(name for name, concept in TOPICS.items() if concept.area == area)
        reason = "该领域暂无记录，提供入门示例"
    else:
        return dict(anchor=None, reason="暂无记录，指定一个主题或领域即可查看入门路径。", steps=[])

    level = stage(anchor)
    steps = []
    included = {topic_key(anchor)}

    def step(name, shared=False):
        item = suggestion(name, stage(name))
        item["goal"] = GOALS[item["level"]]
        last = latest.get(topic_key(name))
        item["hint"] = last["next"] if last else ""
        if shared:
            item["why"] = "两个主题曾出现在同一工作场景，可以对照它们各自解决的问题。"
            item["signal"] = "如果只改变其中一项，预期哪条可观察的结果会改变？"
        steps.append(item)
        included.add(topic_key(name))

    follow = latest.get(topic_key(anchor), {}).get("next")
    if level not in ("applied", "reused") or follow:
        step(anchor)
    if anchor in TOPICS:
        for name in TOPICS[anchor].related:
            if area and TOPICS[name].area != area:
                continue
            if stage(name) not in ("applied", "reused"):
                step(name)
                if len(steps) == 3:
                    break

    # A shared scene suggests a comparison, never a synonym, prerequisite or evidence transfer.
    if len(steps) < 3 and topic_key(anchor) in latest:
        scene = normalized(latest[topic_key(anchor)]["scene"])
        for row in reversed(selected):
            other = canonical(row["topic"])
            if (topic_key(other) not in included and normalized(row["scene"]) == scene
                    and stage(other) not in ("applied", "reused")):
                step(other, shared=True)
                if len(steps) == 3:
                    break
    if not steps:
        step(anchor)
    return dict(anchor=anchor, level=level, reason=reason, steps=steps)


def profile(rows: list, *, area=None, baseline=None) -> dict:
    domains = {}
    selected = [r for r in rows if not area or r["area"] == area]
    for key in AREAS:
        if area and key != area:
            continue
        group = [r for r in selected if r["area"] == key]
        records = sorted(strongest(group).values(), key=lambda r: r["date"], reverse=True)
        topics = []
        for record in records:
            name = canonical(record["topic"])
            previous = (baseline or {}).get(topic_key(name))
            level = higher(record["level"], previous)
            item = dict(topic=name, level=level, date=record["date"] if level == record["level"] else None)
            if baseline is not None:
                item.update(previous=previous, observed=record["level"])
            topics.append(item)
        stages = {level: sum(r["level"] == level for r in topics) for level in LEVELS}
        domains[key] = dict(topics=topics, stages=stages, applied=stages["applied"] + stages["reused"],
                            path=learning_path(group, area=key, baseline=baseline) if group else None)
    return dict(domains=domains, count=len(selected), path=learning_path(selected, area=area, baseline=baseline))
