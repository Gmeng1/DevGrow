#!/usr/bin/env python3
"""DevGrow · stand-alone local CLI. Run with Python 3.10+."""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

from concepts import SCENARIOS, SPECIALISTS
from growth import learning_path, profile
from journal import AREAS, LEVELS, MODES, TASKS, append, edit, iso_day, matching, new_entry, read, resolve
from report import growth_markdown, markdown, month_profile, summarize, webpage


def parse():
    p = argparse.ArgumentParser(description="DevGrow · 学习记录与每周回顾")
    p.add_argument("--version", action="version", version="DevGrow 0.3.0")
    p.add_argument("--home", type=Path, help="独立数据目录。默认读取 DEVGROW_HOME 或 ~/.devgrow")
    group = p.add_subparsers(dest="cmd", required=True)
    group.add_parser("status", help="查看模式和记录开关")
    cfg = group.add_parser("settings", help="更改默认偏好")
    cfg.add_argument("--mode", choices=MODES)
    cfg.add_argument("--recording", choices=("on", "off"))
    choose = group.add_parser("resolve", help="为本次任务选择深度，不写文件")
    choose.add_argument("--brief", action="store_true", help="日常使用，仅返回模式、记录权限和证据阶段")
    choose.add_argument("--task", choices=TASKS, default="work")
    choose.add_argument("--mode", choices=MODES, help="仅本次覆盖默认模式")
    choose.add_argument("--topic", help="持续记录开启时可查同主题阶段")
    choose.add_argument("--scenario", choices=SCENARIOS, help="从工作情境中选择一个易忽略的判断")
    choose.add_argument("--scope", choices=SPECIALISTS, help="完整专项工作，返回匹配的技能名")
    for name, summary in (("profile", "六个领域的能力画像"), ("path", "给出有依据的学习路径")):
        query = group.add_parser(name, help=summary)
        filters = query.add_mutually_exclusive_group()
        filters.add_argument("--area", choices=AREAS)
        if name == "path":
            filters.add_argument("--topic", help="从指定主题开始")
        period = query.add_mutually_exclusive_group()
        period.add_argument("--date", type=iso_day, default=date.today(), help="截至当日，默认今天")
        if name == "profile":
            period.add_argument("--month", help="只回顾指定月份有活动的主题，格式 YYYY-MM")
        query.add_argument("--format", choices=("md", "json"), default="md")
    add = group.add_parser("record", help="保存一条脱敏判断")
    consent = add.add_mutually_exclusive_group()
    consent.add_argument("--auto", choices=("growth", "correction"), help="经持续授权的选择性记录")
    consent.add_argument("--once", action="store_true", help="本次明确同意，保持持续开关不变")
    add.add_argument("--date", type=iso_day, default=date.today())
    add.add_argument("--stdin", action="store_true", help="从标准输入读取一条 JSON 摘要，避免内容出现在命令参数里")
    add.add_argument("--topic")
    add.add_argument("--area", choices=AREAS)
    add.add_argument("--scene")
    add.add_argument("--lesson")
    add.add_argument("--level", choices=LEVELS)
    add.add_argument("--evidence")
    add.add_argument("--next")
    hist = group.add_parser("history", help="查看最近的记录和编号")
    hist.add_argument("--topic")
    hist.add_argument("--limit", type=int, default=10)
    remove = group.add_parser("forget", help="只删除给定编号的那一条")
    remove.add_argument("id")
    week = group.add_parser("weekly", help="按本地公历周汇总")
    when = week.add_mutually_exclusive_group()
    when.add_argument("--date", type=iso_day, help="选择指定日期所在的周一至周日")
    when.add_argument("--last", action="store_true", help="上一完整周")
    week.add_argument("--format", choices=("md", "json", "html"), default="md")
    week.add_argument("--out", type=Path, help="另存为新文件，默认只输出到终端")
    opts = p.parse_args()
    if opts.cmd == "settings" and opts.mode is None and opts.recording is None:
        p.error("请指定 --mode 或 --recording。")
    if opts.cmd == "history" and opts.limit < 1:
        p.error("--limit 至少为 1。")
    return opts


def emit(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def record_fields(args):
    required = {"topic", "area", "scene", "lesson"}
    allowed = required | {"level", "evidence", "next"}
    fields = {k: v for k, v in vars(args).items() if k in allowed and v is not None}
    if args.stdin:
        if fields:
            raise ValueError("--stdin 与摘要参数不能混用。")
        fields = json.load(sys.stdin)
    if (not isinstance(fields, dict) or not required <= fields.keys() <= allowed
            or not all(isinstance(v, str) for v in fields.values())):
        raise ValueError("请提供 topic、area、scene、lesson，可选 level、evidence、next，均为文本。")
    fields["next_step"] = fields.pop("next", "")
    return fields


def run(args):
    home = (args.home or Path(os.environ.get("DEVGROW_HOME") or "~/.devgrow")).expanduser()
    if args.cmd == "record":
        if not args.once and not read(home)["recording"]:
            raise ValueError("记录默认关闭。需要仅记这一条时，加 --once 明确同意。")
        row = new_entry(day=args.date, **record_fields(args))
        with edit(home) as state:
            uid, created = append(state, row, once=args.once, auto=args.auto)
        emit(dict(id=uid, created=created))
    elif args.cmd == "forget":
        if not home.exists():
            raise ValueError("找不到记录。")
        with edit(home) as state:
            rows = state["entries"]
            item = next((r for r in rows if r["id"] == args.id), None)
            if not item:
                raise ValueError("没有这个编号，记录未变。")
            rows.remove(item)
        emit(dict(deleted=args.id))
    elif args.cmd in ("status", "settings"):
        if args.cmd == "settings":
            with edit(home) as state:
                if args.mode:
                    state["mode"] = args.mode
                if args.recording:
                    state["recording"] = args.recording == "on"
        else:
            state = read(home)
        emit(dict(mode=state["mode"], recording=state["recording"], count=len(state["entries"])))
    elif args.cmd == "resolve":
        emit(resolve(read(home), args.task, args.mode, args.topic, scenario=args.scenario, scope=args.scope, brief=args.brief))
    elif args.cmd in ("profile", "path"):
        entries = read(home)["entries"]
        if getattr(args, "month", None) is not None:
            data = month_profile(entries, args.month, area=args.area)
        else:
            rows = [r for r in entries if r["date"] <= args.date.isoformat()]
            if args.cmd == "profile":
                data = profile(rows, area=args.area)
            else:
                data = learning_path(rows, area=args.area, topic=args.topic)
            data["as_of"] = args.date.isoformat()
        if args.format == "json":
            emit(data)
        else:
            sys.stdout.write(growth_markdown(data))
    elif args.cmd == "history":
        emit(list(reversed(matching(read(home), args.topic)[-args.limit:])))
    elif args.cmd == "weekly":
        anchor = args.date or date.today() - timedelta(days=7 if args.last else 0)
        data = summarize(read(home)["entries"], anchor)
        if args.format == "json":
            result = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        elif args.format == "html":
            result = webpage(data)
        else:
            result = markdown(data)
        if args.out:
            output = args.out.expanduser()
            if output.resolve() in ((home / "state.json").resolve(), (home / ".write.lock").resolve()):
                raise ValueError("不能将报告写入记录或锁文件。")
            with open(output, "x", encoding="utf-8", opener=lambda path, flags: os.open(path, flags, 0o600)) as f:
                f.write(result)
            emit(dict(saved=str(output)))
        else:
            sys.stdout.write(result)


if __name__ == "__main__":
    try:
        run(parse())
    except FileExistsError:
        sys.exit("DevGrow · 文件已存在，请换一个新文件名。")
    except (OSError, ValueError, OverflowError) as err:
        sys.exit(f"DevGrow · {err}")
