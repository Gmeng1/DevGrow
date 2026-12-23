"""Rebuild the public demo from fictional inputs. Never open a user's journal."""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/devgrow/scripts"))
from journal import new_entry, resolve, validate
from growth import learning_path, profile
from report import growth_markdown, markdown, month_profile, summarize, webpage


def build():
    sample = json.loads((ROOT / "examples/scenarios.json").read_text(encoding="utf-8"))
    entries = []
    for i, fields in enumerate(sample["entries"], 1):
        row = new_entry(day=date.fromisoformat(fields[0]), area=fields[1], topic=fields[2],
                        scene=fields[3], lesson=fields[4], level=fields[5], evidence=fields[6],
                        next_step=fields[7])
        row["id"] = f"{i:010x}"
        entries.append(row)
    validate(dict(schema=1, mode="auto", recording=False, entries=entries))
    report = summarize(entries, date.fromisoformat(sample["week"]))
    for case in sample["cases"]:
        case["continuation"] = []
        for rows in ([], [r for r in entries if r["date"] < report["days"][0]], entries):
            snapshot = dict(schema=1, mode="auto", recording=True, entries=rows)
            choice = resolve(snapshot, "learn", topic=case["topic"], brief=True,
                             as_of=date.fromisoformat(report["days"][-1]))
            case["continuation"].append(choice)
    cutoff = report["days"][-1]
    history = [r for r in entries if r["date"] <= cutoff]

    monthly = month_profile(entries, cutoff[:7])

    def example(data):
        return "> 演示档案 · 所有案例和证据均为虚构。\n\n" + growth_markdown(dict(data, as_of=cutoff))

    return {"weekly.md": markdown(report, demo=True),
            "profile.md": example(profile(history)),
            "monthly.md": example(monthly),
            "path.md": example(learning_path(history, topic="Streaming")),
            "preview.html": webpage(report, examples=sample["cases"], monthly=monthly)}


if __name__ == "__main__":
    for name, source in build().items():
        (ROOT / "examples" / name).write_text(source, encoding="utf-8")
        print("examples/" + name)
