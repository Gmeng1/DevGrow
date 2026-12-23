"""Curated equivalences and adjacent concepts. No network or fuzzy matching."""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Concept:
    area: str
    aliases: tuple[str, ...]
    related: tuple[str, ...]
    why: str
    signal: str


# Each relationship is a possible next decision, never proof of proficiency.
TOPICS = {
    "流式输出": Concept("ai", ("流式传输", "Streaming", "streaming output", "流式响应"),
                    ("首词元延迟", "请求取消", "回答质量评估"),
                    "全文生成完才逐字播放，用户仍然要等。",
                    "模拟分三段发送，确认第一段有用文字在第三段抵达前可见。"),
    "首词元延迟": Concept("ai", ("TTFT", "time to first token", "首个 Token 延迟"),
                     ("流式输出", "回答质量评估"),
                     "模型很快返回第一个词元，用户也可能迟迟看不到有用的内容。",
                     "分别标记首个词元到达和首段有效文字可见的时间，定位中间的等待。"),
    "请求取消": Concept("engineering", ("request cancellation", "取消请求"),
                    ("流式输出", "幂等性"),
                    "停止页面播放后，旧请求仍可能更新下一条回答。",
                    "取消后立即发出新请求，确认旧回复不再追加，再单独核对服务端是否停止计算。"),
    "回答质量评估": Concept("ai", ("response evaluation", "回复质量评估"),
                      ("上下文管理", "指标口径", "单位经济模型"),
                      "提早出现一句问候，不一定让用户更快解决问题。",
                      "对同一组问题比较答案正确率、有效首段时间和再次求助率。"),
    "上下文管理": Concept("ai", ("context management", "上下文窗口管理"),
                     ("回答质量评估", "工具调用"),
                     "历史消息过长时，关键约束可能在裁剪中丢失。",
                     "用含前置条件的多轮问题，比较摘要前后是否仍遵守该条件。"),
    "工具调用": Concept("agent", ("tool calling", "function calling", "函数调用"),
                    ("工具权限", "结果验证", "幂等性"),
                    "模型选对工具只代表生成了调用意图。",
                    "对照调用参数、实际执行回执和最终回答，模拟工具失败时不应报告成功。"),
    "工具权限": Concept("agent", ("tool authorization", "工具授权"),
                    ("结果验证", "工具调用"),
                    "模型愿意回答和当前用户有权执行操作是两个问题。",
                    "在模拟工具中让无权限账号提交格式正确的请求，确认执行端拒绝且不返回受限内容。"),
    "结果验证": Concept("agent", ("tool result verification", "工具结果验证"),
                    ("工具权限", "幂等性"),
                    "收到成功回执时，目标状态可能还未改变。",
                    "区分已受理和已完成，核对请求对应的最终状态后再确认成功。"),
    "幂等性": Concept("engineering", ("幂等", "idempotency", "idempotence"),
                   ("重试策略", "结果验证"),
                   "按钮置灰无法阻止回执丢失后的再次提交。",
                   "模拟处理成功但回执丢失，同批重试只产生一次结果，主动新建可以再提交。"),
    "重试策略": Concept("engineering", ("retry policy", "重试机制", "retry strategy"),
                    ("幂等性", "请求取消"),
                    "对永久错误反复重试会延长等待，甚至放大故障。",
                    "区分临时不可用和参数错误，分别确认重试上限、退避与停止条件。"),
    "需求验证": Concept("product", ("需求假设验证", "feature validation"),
                    ("需求发现", "指标口径"),
                    "用户提出的功能只是解决问题的一种候选方式。",
                    "对照用户操作和失败发生的时间，找出能区分两种原因的信号。"),
    "需求发现": Concept("product", ("needs discovery", "用户需求发现"),
                    ("需求验证", "单位经济模型"),
                    "直接照着功能建议开发，可能遗漏用户真正希望避免的损失。",
                    "确认谁在哪一步受阻、如何绕过、重复出现时要付出多少成本。"),
    "指标口径": Concept("data", ("指标定义", "metric definition", "metric definitions"),
                    ("对照实验", "单位经济模型", "回答质量评估"),
                    "分母或统计窗口发生变化，同名指标就可能无法比较。",
                    "固定人群、分母与观察窗口，同时核对退出率和重复求助率。"),
    "对照实验": Concept("data", ("controlled experiment", "对照试验"),
                    ("指标口径", "单位经济模型"),
                    "上线前后发生的变化也可能来自人群差异或季节变化。",
                    "核对分组方式、观察窗口和同期干扰，检查主要指标与负面影响。"),
    "单位经济模型": Concept("business", ("unit economics", "单位经济效益"),
                      ("边际成本", "指标口径"),
                      "总成本下降时，单次成功服务的成本仍可能上升。",
                      "把人工、返工与模型费用合计，除以同口径下真正解决的问题数。"),
    "边际成本": Concept("business", ("marginal cost",),
                    ("单位经济模型", "需求验证"),
                    "历史平均成本无法直接说明多服务一位用户要花多少钱。",
                    "估算多一批用户产生的新增成本，检查是否跨过扩容或人工排班的门槛。"),
}

# Order matters only when the request does not specify a particular topic.
SCENARIOS = {
    "chat": ("流式输出", "请求取消", "首词元延迟", "上下文管理", "回答质量评估"),
    "agent": ("工具权限", "工具调用", "结果验证"),
    "retry": ("幂等性", "重试策略", "请求取消"),
    "feature": ("需求发现", "需求验证", "指标口径"),
    "metrics": ("指标口径", "对照实验", "单位经济模型"),
    "cost": ("单位经济模型", "边际成本", "指标口径"),
}

SPECIALISTS = {
    "feature-review": "identify-assumptions-existing",
    "architecture": "architecture-designer",
    "dashboard": "metrics-dashboard",
}


def normalized(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


ALIASES = {}
for name, concept in TOPICS.items():
    for term in (name, *concept.aliases):
        key = normalized(term)
        if key in ALIASES and ALIASES[key] != name:
            raise ValueError(f"重复别名 {term}")
        ALIASES[key] = name


def canonical(value: str) -> str:
    return ALIASES.get(normalized(value), value.strip())


def topic_key(value: str) -> str:
    return normalized(canonical(value))


def suggestion(topic: str, level: str | None) -> dict:
    concept = TOPICS.get(topic)
    return dict(topic=topic, level=level,
                why=concept.why if concept else "当前判断依赖的条件可能会变化。",
                signal=concept.signal if concept else "找出一个会改变原判断的条件，并说明如何观察它。",
                related=list(concept.related) if concept else [])


# An observable distinction and one question. These are prompts, never learner diagnoses.
QUESTIONS = {
    "流式输出": ("把等待拆成几段，区分内容到达和用户读到。",
              "首段有用文字何时抵达浏览器，又何时显示？两者之间的时间花在哪里？"),
    "幂等性": ("先分清用户的意图。相同的两次操作，可能是一次失败重试，也可能是用户主动再做一次。",
             "如果服务端已经成功，回执却丢了，如何让重试复用原结果，同时允许用户主动再提交一次？"),
    "指标口径": ("先找另一种能解释好消息的原因，再决定是否扩大投入。",
               "在同一批用户、同一观察窗口里，哪个指标能区分问题真的解决了，还是用户放弃了？"),
    "工具权限": ("模型选对了工具，仍要验证执行端有没有检查权限。",
              "如果模型传入一条格式正确但用户无权操作的请求，哪一层会拒绝，怎么验证？"),
}
BY_AREA = {
    "ai": ("分开看过程和用户得到的结果。", "输入保持相同时，用什么结果证明用户更容易完成任务了？"),
    "agent": ("沿着意图、执行和结果逐段核对。", "除了工具返回成功，什么证据能证明目标状态真的改变了？"),
    "engineering": ("先找能区分两种原因的信号。", "哪次观察能排除另一个原因，并证明这项改动确实有效？"),
    "data": ("先确认比较条件相同。", "如果人群、分母和观察期保持一致，结论还成立吗？"),
    "product": ("把提出的功能还原为要解决的困难。", "用户卡在哪一步？如果只消除这一步的阻碍，怎样确认问题解决了？"),
    "business": ("把收益与新增成本放在同一单位下比较。", "把返工和新增服务成本算进去，多解决一次问题还值得吗？"),
}


def reflection(row):
    method, question = QUESTIONS.get(canonical(row["topic"]), BY_AREA[row["area"]])
    hint = row["next"]
    if hint.endswith(("？", "?")):
        question = hint
    return dict(method=method, question=question)
