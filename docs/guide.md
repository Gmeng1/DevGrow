# DevGrow 使用手册

[回到首页](../README.md) · [技能规则](../skills/devgrow/SKILL.md) · [周报样例](../examples/weekly.md)

## 从一次试用开始

没有安装也能从仓库根目录试跑。下面的命令在临时目录建立独立档案。所有命令使用同一终端，退出括号中的子进程后不会改变个人配置。示例中的操作与证据都是虚构的。

```sh
(
  set -eu
  DEVGROW_HOME="$(mktemp -d)"
  export DEVGROW_HOME
  cli=skills/devgrow/scripts/devgrow.py
  python3 -B "$cli" status
  python3 -B "$cli" resolve --brief --task learn --topic 流式输出
  python3 -B "$cli" settings --recording on
  python3 -B "$cli" record --auto growth --area ai --topic 流式输出 \
    --scene 等待客服回复 --lesson 分开测量首段可见时间与全文完成时间。
  python3 -B "$cli" resolve --brief --task learn --topic 流式输出
  python3 -B "$cli" record --auto growth --stdin <<'JSON'
{
  "area": "ai",
  "topic": "流式输出",
  "scene": "客服测试页",
  "lesson": "首段抵达浏览器后还要确认页面可见。",
  "level": "applied",
  "evidence": "模拟用户自述，在分三段返回的测试页中确认第一段提前显示。",
  "next": "如果第一段只有问候语，如何判断用户少等了多久？"
}
JSON
  python3 -B "$cli" resolve --brief --task learn --topic 流式输出
  python3 -B "$cli" weekly --format html --out "$DEVGROW_HOME/week.html"
  python3 -B "$cli" weekly
)
```

三次 `resolve` 应依次返回 `light`、`deep`、`mentor`。复制最后一个 `saved` 字段里的地址到浏览器，即可打开本次试跑的报告。临时目录中包含两条虚构记录和一份 HTML。

## 平时不用管理模式

DevGrow 先完成工作。能够当场讲清的判断直接融入原回答。用户提供的需求已经足够明确时，通常无需改写。日常不展示学习阶段或要求用户确认学会。可以随时说“这次只给结果”“把原因展开讲”或“这次别记”。

在已有工程中完整评审功能假设、设计系统架构或规划指标看板时，宿主可使用已提供的 `identify-assumptions-existing`、`architecture-designer`、`metrics-dashboard`。缺少这些技能仍然可以使用 DevGrow。

## 记录与控制

从项目根目录运行 `python3 -B skills/devgrow/scripts/devgrow.py`，后接以下参数。安装后可改用对应目录下的 `scripts/devgrow.py`。加 `--help` 查看完整列表。

| 参数 | 用途 |
| --- | --- |
| `status` | 查看模式、开关和条数。 |
| `settings --recording on` / `settings --recording off` | 明确开启或停止持续记录。关闭后保留历史，日常不再自动参考。 |
| `record --once --stdin` | 只存标准输入中的这条 JSON，不改变持续开关。 |
| `record --auto growth --stdin` | 需要持续授权。记录首次接触、阶段提升或有新证据的新场景应用，跳过普通复述。 |
| `record --auto correction --stdin` | 保存本人已说明证据的纠偏。与单次授权互斥。 |
| `history --topic Streaming --limit 3` | 主动查看最近三条同主题记录及其编号。 |
| `forget 0123456789` | 用实际的完整编号替换示例编号，从本地档案删除指定一条。 |
| `settings --mode auto` | 恢复自动选择。旧版 `focus`、`light`、`deep`、`mentor` 偏好继续有效。 |
| `resolve --brief --topic Streaming` | 仅返回本轮模式、记录开关和最高阶段。省略 `--brief` 可查详细建议。 |

宿主根据任务语境判断是否有值得记录的内容，每次工作至多自动留一条。脚本复核开关、证据字段及重复情况。助手完成的工作只能说明用户接触过概念。能解释、已应用、已迁移都要求使用者自己的证据。脚本无法独立核实自述。[字段和授权](../skills/devgrow/references/journal.md)

## 回顾需要时才生成

| 参数 | 范围 |
| --- | --- |
| `weekly` / `weekly --last` | 本周或上一个完整自然周的短报。 |
| `weekly --date 2026-12-16 --format html --out week.html` | 该日期所在的周一至周日。请使用仓库外的新文件名。 |
| `weekly --format json` | 兼容旧版的当周明细、统计、进阶信息，另有 `digest` 短报。 |
| `profile --month 2026-12` | 指定月份活跃主题的变化。年月格式固定为 YYYY-MM。 |
| `profile --date 2026-12-20` | 截至当日的累计画像。省略日期默认今天。 |
| `path --topic Streaming` / `path --area agent` | 从一个主题或领域延伸，二选一。 |

- 按运行机器的本地日历选期。历史最高阶段与本周活动分开计算。上周已实践、本周只读过一次，画像保留“已应用”，当周实践数不增加，推荐跳过入门。月度回顾从以往最高阶段或本月首次记录开始计算。不会用所选期间以后的记录预测过去。
- 周报优先选择高阶段的实际证据，保留一个判断和一个能直接问的问题。没有体现变化的重复接触只返回简短说明。没有记录时不会生成虚构内容。脚本使用本期笔记和通用问法，助手结合具体工作补充上下文。HTML 明细默认折叠，仍保存在文件内。Markdown 默认只含短报。
- `Streaming` 和“流式传输”按同一主题计算。未收录的概念也可以直接记录。在同一工作场景出现的不同主题可用于对照，不互相授予阶段。若有自己的后续问题，可写入 `next`。查看[画像](../examples/profile.md)、[路径](../examples/path.md)、[周报](../examples/weekly.md)或[月度示例](../examples/monthly.md)。
- 需要自动回顾时，可让自己的调度器在本地周一执行 `weekly --last`，并确认调度器使用相同数据目录和时区。安装不会启动后台任务。

## 隐私与升级

子命令前的 `--home 目录` 优先于 `DEVGROW_HOME`，默认使用 `~/.devgrow`。不同工作环境若需隔离，请使用各自的私有目录。原有 v0.1 / v0.2 档案可直接使用，不需要迁移。先将旧技能完整移出技能搜索目录备份，再更换技能目录，避免重复触发。

档案为明文 JSON。不要传入客户、内部地址、源码、凭证等私密信息。脚本只能阻止少部分敏感格式。优先用标准输入传脱敏摘要，注意终端命令历史与模型上下文。读取或校验失败时先核对备份，不要覆盖原文件。删除本地条目不会撤回已导出文件或发送过的内容。
