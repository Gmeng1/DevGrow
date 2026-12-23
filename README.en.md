<h1 align="center">
  <img src="docs/devgrow.svg" alt="DevGrow" width="100%">
</h1>

<h3 align="center">Get better at engineering while AI writes your code.</h3>

<p align="center">
  <a href="README.md">中文</a> ·
  <a href="#install">Install</a> ·
  <a href="#try-it">Try it</a> ·
  <a href="#learning-history">History</a> ·
  <a href="docs/guide.md" title="Guide in Chinese">Guide</a>
</p>

**DevGrow is a coding mentor for Codex.** Give Codex your task as usual. It does the work first. When a missing detail could change the design, the acceptance criteria, or the cost, DevGrow explains it in a sentence or two. No learning history required.

## Can one button prevent two imports?

**You ask**

> People keep importing the same file twice. Disable the submit button after the first click.

**DevGrow points out**

> That handles double clicks. What if the import succeeds, the browser never gets the response, and the user refreshes and tries again? Could we write the same rows twice?

**A sharper question for next time**

> Check how the import handles retries. If the first attempt succeeds but the response is lost, can a retry return the original result? Can the user still start a separate import of the same file on purpose?

This is **idempotency**. Retrying the same operation should have the same effect as doing it once. The same question comes up when sending a message or placing an order. How do you tell a retry from a new request?

## Install

On macOS or Linux, clone or download the repository, then run this from its root. The command leaves existing installations untouched.

```sh
mkdir -p "$HOME/.agents/skills"
target="$HOME/.agents/skills/devgrow"
if [ -e "$target" ] || [ -L "$target" ]; then
  echo "DevGrow already exists. Check the installed version first."
else
  cp -R skills/devgrow "$target"
fi
```

In a new Codex conversation, describe your task or call `$devgrow` directly.

```text
$devgrow Should our support bot
have access to order details?
Discuss the design only.
What would change your decision?
```

<details>
<summary>Install for one project or upgrade an existing copy</summary>

Copy [skills/devgrow](skills/devgrow) into the target project's `.agents/skills/devgrow` directory. Keep only one active copy. Before upgrading, back up the previous version outside the skill search path. Your v0.2.0 archive and recording preference carry over.

[Codex skill locations](https://developers.openai.com/codex/skills/) · [Upgrade guide (中文)](docs/guide.md#隐私与升级)

</details>

## Where does it help?

| Your question | What DevGrow helps you check |
| --- | --- |
| “Our chatbot feels slow. Add a typing effect?” | **Requirements.** Do users need the first useful sentence sooner, or the whole answer sooner? |
| “The server streams. Why does the answer appear all at once?” | **Debugging.** Compare when the server sends a chunk, the browser receives it, and the page displays it. |
| “The refund agent got a success response. Has the money arrived?” | **Agent actions.** Which status confirms settlement? A successful response may only mean the request was accepted. |
| “Fewer people ask for a human. Should we expand the bot?” | **Metrics.** Check repeat contacts and abandonment. Hiding the handoff button could also explain the drop. |
| “Is a more expensive coding model worth it?” | **Trade-offs.** Compare cost per accepted task, including retries, reviews, and rework. |

Ask for a deeper explanation or say “just the result.” DevGrow skips coaching for simple edits, emergencies, and strict output formats. It can work with specialist skills for feature reviews, architecture, and dashboard planning, but works on its own.

## Try it

Save [preview.html](examples/preview.html) and open it locally. Switch between chat latency, duplicate submissions, and a misleading metric. Expand a case to see how the lesson applies elsewhere.

<details>
<summary>Preview the offline demo (中文)</summary>

[![DevGrow demo showing time to first useful text in a chat interface](docs/preview.png)](examples/preview.html)

</details>

The demo uses fictional records and scripted responses. It never reads your notes. Codex coaches you in the language of your conversation. The demo, command-line output, and reports are currently in Chinese.

## Learning history

**Ongoing recording is off by default.** You can save a single note or opt into follow-up across sessions. Notes, history, and reports require Python 3.10+ and use only the standard library.

| Goal | Ask Codex |
| --- | --- |
| Save once | “Save just this decision about streaming.” |
| Continue across sessions | “Keep recording useful new decisions.” Say “skip this one” at any time. |
| [Find a next step](examples/path.md) | “Based on my notes, what should I learn next about streaming?” |
| [Review a week](examples/weekly.md) | “Which decision got new evidence last week? What should I ask next time?” |
| [Review a month](examples/monthly.md) or [see your profile](examples/profile.md) | “Show me what changed this month and my overall progress.” |
| Manage notes | “Turn recording off and list my last three notes.” You can also delete a note by ID. |

<details>
<summary><strong>Exposure → Explanation → Application → Transfer</strong> across real tasks</summary>

Consider the duplicate import again.

- **Exposure** — Codex fixed the bug and you saw the solution.
- **Explanation** — You explained why disabling the button cannot handle a lost response.
- **Application** — You simulated the lost response and verified that retrying created no extra rows.
- **Transfer** — You applied the same idea to messaging and tested both retries and intentional resends.

DevGrow adjusts its explanations to the evidence you provide. A task completed by the assistant alone counts as exposure. Turning recording off stops automatic saving and use of history. Your previous notes remain available.

</details>

<details>
<summary>Weekly reports and progress profiles (中文)</summary>

A weekly review highlights one change, a better question, and a next step. Export it as Markdown, HTML, or JSON. The monthly view covers active topics. The cumulative profile shows the highest supported stage for each topic across six domains.

Reports run on demand and flag missing evidence. DevGrow does not scan old conversations, schedule a curriculum, or push reports.

[![Weekly review using fictional notes](docs/weekly.png)](examples/weekly.md)

[![Cumulative profile using fictional notes](docs/profile.png)](examples/profile.md)

</details>

<details>
<summary>Local storage, privacy, and CLI commands</summary>

The scripts make no network calls. Notes and preferences are stored as plaintext in `~/.devgrow/state.json` by default. Use `DEVGROW_HOME` to isolate projects. Tool output can enter the host model's context. HTML exports include all notes for the week, even when collapsed. Review them before sharing.

Run these commands from the repository root.

```sh
python3 -B skills/devgrow/scripts/devgrow.py status
python3 -B skills/devgrow/scripts/devgrow.py weekly --last
python3 -B skills/devgrow/scripts/devgrow.py profile --month 2026-12
python3 -B -m unittest discover -s tests -v
```

Use `history` to find a note and `forget` with its full ID to remove it.

</details>

---

[DevGrow v0.3.0](CHANGELOG.md) · [Skill instructions](skills/devgrow/SKILL.md) · [Build the free Agensi edition](platforms/agensi/README.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
