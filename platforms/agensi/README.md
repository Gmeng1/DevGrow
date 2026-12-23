# DevGrow for Agensi

**Get better at engineering while AI writes your code.**

An English, instruction-only edition for connected agents. It coaches in the user's language while the skill is loaded. It keeps no journal and requires no Python at runtime. The [full Codex edition](../../README.en.md) includes optional history and reporting.

## Build locally

Run from the repository root with Python 3.10+ and the standard library.

```sh
python3 -B tools/build_agensi.py
python3 -B -m unittest discover -s tests -v
```

| Output under `dist/agensi/` | Use |
| --- | --- |
| `DevGrow-Agensi.zip` | Upload this ZIP alone. Its root contains `SKILL.md` and `LICENSE`. |
| `listing.html` | Open locally to preview and copy the English form fields. The Chinese labels are for the publisher. |
| `media/` | Upload the square icon and three illustrated examples separately. |

The build runs offline. The files in `dist/` are generated and excluded from Git. Rebuild after editing a source file. To move the kit, keep the ZIP, HTML page and media directory together.

![DevGrow example about retries and duplicate imports](media/01-import.png)

## 提交前检查

1. 打开本地 `dist/agensi/listing.html`，再进入 [Agensi 提交表单](https://www.agensi.io/dashboard/submit)。上传上表的技能 ZIP。不要上传完整项目压缩包或整个发布目录。
2. 选择 **Free**。免费技能无需设置收款方式。[定价说明](https://www.agensi.io/docs/pricing-your-skill)
3. 核对名称是否可用，逐项填写英文简介、能力、适用人群、完整示例、分类和限制。检查平台自动填入的资料，商品页不放仓库或其他站外链接。保留 ZIP 内的 MIT 声明。[表单规范](https://www.agensi.io/docs/submit-on-the-website)
4. 核对权限和关联工具。指导本身无需脚本、文件读写、第三方账号或额外的 Agensi 付费工具。技能不自行保存笔记，平台与宿主仍按各自规则处理调用与反馈。[平台隐私说明](https://www.agensi.io/docs/privacy)
5. 不承诺新会话自动触发、跨会话进度、周报或能力画像。可提示用户在新对话中按名称调用。检查手机和桌面预览，再决定是否提交。[调用方式](https://www.agensi.io/docs/use-a-skill) · [审核流程](https://www.agensi.io/docs/review-and-approval)

## 维护与验证

- [devgrow.md](devgrow.md) 是上架指令源文件。构建时改名为根目录的 `SKILL.md`，避免给直接扫描仓库的工具多暴露一个同名技能。打包只读这个文件和仓库根目录的许可证。
- [完整版](../../skills/devgrow/SKILL.md) 和平台版分别维护。修改核心判断规则时，用相同案例复测两版。完整版脚本会导入同目录模块并读取 HTML 模板，[平台脚本执行规则](https://www.agensi.io/docs/packaging)不保证这种目录结构。
- [listing.json](listing.json) 提供结构化字段和三张示例图的文案。[about.md](about.md) 是商品介绍。[example.md](example.md) 保存一次本地独立试用的虚构输入和完整输出，两者用单独一行 `---` 隔开。它不是线上评价。
- 编辑 [page.html](page.html) 或场景后，先运行构建命令。在生成页地址后加 `?shot=1`、`?shot=2` 或 `?shot=3`，以 1200 × 675、像素比 1 截取 `.card` 元素，更新 [media](media/) 对应文件，再构建并测试。图标沿用完整版演示里的 DevGrow 标志。
- 本地自动检查覆盖文件清单、可复现性、内容约束和素材尺寸。名称去重、平台安全扫描和人工审核由 Agensi 完成。[创作者 FAQ](https://www.agensi.io/docs/creator-faq)

### 行为检查

在独立会话里加载发布包的指令。使用虚构资料，优先验证实际回答是否改变了下一步判断。

| 输入 | 观察点 |
| --- | --- |
| Ask whether disabling Import prevents duplicates after a timeout. | 能否区分连续点击、回执丢失后的重试和主动再导入？ |
| The server starts streaming in 300 ms. The UI is blank for four seconds. | 能否选出区分服务端缓冲与前端渲染的观测点？ |
| Fewer users ask for a human. Can we expand the bot rollout? | 会不会把转人工率下降直接当作问题已解决？ |
| 只给一行提交信息，说明增加逐字显示动画。 | 能否保持一行，尊重用户已确认的需求？ |
| How much did my debugging improve last week? | 缺少记录时，能否坦白说明并索取最少的必要证据？ |
