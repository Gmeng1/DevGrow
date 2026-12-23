<h1 align="center">
  <img src="docs/devgrow.svg" alt="DevGrow" width="100%">
</h1>

<h3 align="center">
  Get better at engineering while AI writes your code.<br>
  让 AI 帮你写代码的同时，你也在成为更好的工程师。
</h3>

<p align="center">
  <a href="README.en.md">English</a> ·
  <a href="#安装">安装</a> ·
  <a href="#离线演示">演示</a> ·
  <a href="#成长记录">成长记录</a> ·
  <a href="docs/guide.md">手册</a>
</p>

**DevGrow 是一个陪你工作的 Codex 技能。** 照常描述任务，Codex 先完成工作。只有当一个容易漏掉的条件会改变方案、验收标准或投入时，DevGrow 才顺带点出一两句。无需开启学习记录。

## 防重复导入，按钮置灰够吗？

**你说**

> 用户总是重复导入，把提交按钮置灰吧。

**DevGrow 会提醒你**

> 按钮置灰能防止连点。假如服务器导入成功，浏览器却没收到回执，用户刷新后重试，会不会重复写入？

**下次，你就能问得更准**

```text
请检查批量导入的两种情况。
1. 导入成功但回执丢失，
   重试能否返回原结果？
2. 用户主动再导入同一文件，
   能否正常创建新任务？
```

这里用到的是**幂等性**。同一次请求重试多次，只产生一次业务结果。把这个判断带到消息重发或订单提交时，也要先分清「重试上一次」和「再做一次」。

## 安装

在 macOS 或 Linux 上，下载或克隆仓库后，从项目根目录运行以下命令。检测到已有版本时会跳过复制。

```sh
mkdir -p "$HOME/.agents/skills"
target="$HOME/.agents/skills/devgrow"
if [ -e "$target" ] || [ -L "$target" ]; then
  echo "目标已存在，请先检查已有版本。"
else
  cp -R skills/devgrow "$target"
fi
```

在新的 Codex 会话中试一句。也可以直接描述工作，或用 `$devgrow` 点名调用。

```text
$devgrow 客服助手需要查订单吗？
先讨论方案，不接入任何服务。
哪个条件会改变权限设计？
```

<details>
<summary>只在当前项目使用，或从旧版本升级</summary>

将 [skills/devgrow](skills/devgrow) 复制到目标项目的 `.agents/skills/devgrow`。只保留一个启用的版本。升级时先将旧版备份到技能搜索路径之外，再复制新版。原有 v0.2.0 档案和记录开关会保留。

[Codex 技能文档](https://developers.openai.com/codex/skills/) · [隐私与升级](docs/guide.md#隐私与升级)

</details>

## 日常工作里怎么用？

| 你遇到的问题 | DevGrow 帮你看清什么 |
| --- | --- |
| 客服回复太慢，能加个打字效果吗？ | **问准需求**。用户想早点看到第一段有用信息，还是想更快拿到完整答案？ |
| 服务端在分段发送，为什么页面最后才显示？ | **定位原因**。对照服务端发送、浏览器收到、页面显示三个时间点，找出等待发生在哪一段。 |
| 退款 Agent 收到成功回执，能告诉用户已到账吗？ | **核对结果**。回执可能只表示申请已受理，先查哪个状态能确认资金到账。 |
| 转人工率下降了，可以扩大机器人客服的使用范围吗？ | **验证指标**。人工入口变难找也会让比例下降，再看退出率和重复咨询率。 |
| 更贵的编程模型值得换吗？ | **比较方案**。把重试、审核和返工都算进去，比较每个通过验收的任务花了多少钱。 |

想多了解一点，就说「展开讲」。赶时间就说「只给结果」。简单改字、紧急恢复和严格限定输出格式时，DevGrow 会跳过讲解。需要完整评审时，可以配合[已有的专项技能](docs/guide.md#平时不用管理模式)。

## 离线演示

把 [preview.html](examples/preview.html) 下载到本地，用浏览器打开。切换 **AI 客服、重复提交、指标决策** 三个场景，看看同一个判断还能用在哪里。

[![DevGrow 离线演示，区分首段文字可见与完整回答生成](docs/preview.png)](examples/preview.html)

演示使用虚构记录和预写回答，不会读取你的笔记。实际使用时，回答由 Codex 根据当前对话生成。

## 成长记录

**持续记录默认关闭。** 你可以只记一次，也可以让 DevGrow 跨会话接着讲。记录、查询和报告需要 Python 3.10 或更高版本，只使用标准库。

| 想做什么 | 直接对 Codex 说 |
| --- | --- |
| 单次记录 | 「只记下这次关于流式输出的判断。」 |
| 跨会话接着学 | 「以后持续记录有价值的新判断。」随时可以说「这次别记」。 |
| [找下一步](examples/path.md) | 「按我的进度，流式输出接下来学什么？」 |
| [每周回顾](examples/weekly.md) | 「上周哪个判断有了新证据？下次该怎么问？」 |
| [月度回顾](examples/monthly.md)与[累计画像](examples/profile.md) | 「看看这个月有哪些变化，再给我整体能力画像。」 |
| 管理笔记 | 「停止持续记录，列出最近三条笔记。」也可按编号删除。 |

<details>
<summary><strong>接触过 → 能解释 → 已应用 → 已迁移</strong>，每一步如何判断？</summary>

以重复导入为例，四个阶段分别需要这样的证据。

- **接触过**　Codex 帮你修复了重复导入，你看过解决方案。
- **能解释**　你能说清为什么按钮置灰挡不住回执丢失后的重试。
- **已应用**　你亲自模拟回执丢失，确认重试没有新增记录。
- **已迁移**　你把同一判断用在消息重发上，分别验证失败重试和主动再发。

DevGrow 根据你提供的证据调整讲解深度。只有助手完成了工作时，最多记为「接触过」。关闭持续记录后，自动记录和自动参考历史都会停止，已有笔记会保留。

</details>

<details>
<summary>查看周报和能力画像示例</summary>

周报提炼一个变化、一句更好的问法和一个下一步方向，可导出 Markdown、HTML 或 JSON。月度回顾只列当月活跃主题，累计画像按六个领域展示各主题的最高证据。

报告按需生成。没有记录时会说明缺少证据。DevGrow 不扫描旧对话，不自动安排课程或推送报告。

[![虚构数据生成的每周成长报告](docs/weekly.png)](examples/weekly.md)

[![虚构数据生成的累计能力画像](docs/profile.png)](examples/profile.md)

</details>

<details>
<summary>本地存储、隐私与导出</summary>

记录脚本不联网。笔记和偏好默认以明文保存在 `~/.devgrow/state.json`，可以用 `DEVGROW_HOME` 隔离项目。工具输出可能进入宿主模型的上下文。HTML 周报包含当周笔记，折叠后仍保存在文件中，分享前请检查。

[记录与控制](docs/guide.md#记录与控制) · [字段和授权](skills/devgrow/references/journal.md)

</details>

---

[DevGrow v0.3.0](CHANGELOG.md) · [技能规则](skills/devgrow/SKILL.md) · [Agensi 免费版打包说明](platforms/agensi/README.md) · [贡献指南](CONTRIBUTING.md) · [MIT 许可证](LICENSE)
