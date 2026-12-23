# DevGrow

**DevGrow is a Codex skill that helps you spot missing assumptions, ask better questions and weigh technical decisions while you work.**

v0.3.0 · [简体中文](README.md) · [Try it](#try-it) · [Offline demo](examples/preview.html) · [MIT](LICENSE)

## What can I use today?

**No saved history required.** Describe the task as usual or invoke `$devgrow` explicitly. Codex handles the work first. When a missing condition could change the outcome, DevGrow adds a brief explanation.

| Ask | What you get |
| --- | --- |
| “Make ‘faster chat replies’ testable.” | A measurable outcome and a request you can reuse. |
| “Will disabling the import button prevent duplicates?” | A failure case to check, such as a retry after a lost acknowledgment. |
| “The server streams. Why does the page show everything at once?” | A way to distinguish transport delays from rendering delays. |
| “The refund agent got a success response. Has the money arrived?” | A check that separates request acceptance from the final outcome. |
| “Fewer customers ask for a human. Should we expand the bot?” | An alternative explanation and a way to check repeat contacts and abandonment. |
| “Should we pay for a stronger coding model?” | A comparison of cost per accepted task, including retries, review and rework. |

Ask for a deeper explanation or request the result alone. Simple edits, emergencies and strict output formats skip the lesson. Full feature risk reviews, architecture decisions and dashboard plans can use relevant specialist skills when available. No extra skill is required.

## One example

“Make the chatbot type out its answer.” Waiting for the entire answer and then animating it can leave the initial delay unchanged. Try asking for this instead.

> Measure the time from submission to the first useful passage on screen. Can we show it before the full answer is generated?

[![Work examples](docs/preview.png)](examples/preview.html)

## Try it

Save [preview.html](examples/preview.html) and open it locally. It contains fictional cases and prewritten responses. Select a scenario and expand the example to see the same reasoning in a different context. The host model produces coaching in the conversation language. The CLI, examples and reports are currently in Chinese.

Copy [skills/devgrow](skills/devgrow) to `~/.agents/skills/devgrow` for personal use or `.agents/skills/devgrow` for a project. Back up an existing version outside the skill search path first. See [Codex skills](https://developers.openai.com/codex/skills/) for installation locations. In a new conversation, try this.

```text
$devgrow Help me decide if our customer service agent needs order lookup.
Keep this to a design discussion. What assumption could change the decision?
```

## Review only when useful

**Ongoing recording is off by default.** “Save just this decision” creates one local note. “Keep recording useful new decisions” lets DevGrow refer to prior evidence on the same topic across sessions and save new insights, corrections and practice. “Skip this one” pauses it for the task.

| Ask | What you get |
| --- | --- |
| “What should I learn next about streaming?” | A [suggested path](examples/path.md) based on your notes, or an introductory direction for a new topic. |
| “What changed last week?” | A [weekly review](examples/weekly.md) with one change, a question and a next step when evidence exists. Export as Markdown, HTML or JSON. |
| “Show this month and my overall progress.” | A [monthly review](examples/monthly.md) of active topics and a [cumulative profile](examples/profile.md) across six domains. |
| “Turn recording off and list my last three notes.” | Automatic recording and history use stop. Past notes remain available for explicit queries or deletion by ID. |

The four stages are exposure, explanation, application and transfer. Work completed by the assistant alone counts as exposure. Higher stages require your own evidence. Reports run on demand. DevGrow does not import old conversations, automatically schedule a curriculum or push reports. The [manual](docs/guide.md) covers additional commands.

```sh
python3 -B skills/devgrow/scripts/devgrow.py status
python3 -B skills/devgrow/scripts/devgrow.py weekly --last
python3 -B skills/devgrow/scripts/devgrow.py profile --month 2026-12
python3 -B -m unittest discover -s tests -v
```

Local tools require Python 3.10+ and use only the standard library. The plaintext archive defaults to `~/.devgrow/state.json`. Use `DEVGROW_HOME` to isolate projects. Scripts make no network calls. Your assistant may receive tool output. HTML exports include all notes from that week. Review before sharing. Turning recording off retains past entries. Use `history` and `forget` to remove a note by its full ID.

[What's new](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Skill](skills/devgrow/SKILL.md)
