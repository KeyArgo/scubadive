"""Command-line interface for the clean-room Scubadive rebuild."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Optional

from .commands import CommandError, parse_commands, parse_reply
from .config import Config, ModelSpec
from .executor import DesktopExecutor
from .models import ModelError, ModelRegistry
from .platforms import detect_platform, get_platform
from .prompts import build_system_prompt
from .session import Session
from .store import TaskStore


def _default_config(extra_path: Optional[str] = None) -> Config:
    cfg = Config.load(extra_path)
    return cfg


def cmd_platforms(args: argparse.Namespace) -> int:
    detected = detect_platform()
    for name in ("macos", "linux", "wsl", "windows", "memory"):
        try:
            p = get_platform(name, dry_run=True)
            caps = p.capabilities
            print(
                f"{name:8} {'*' if name == detected else ' '} displays={len(p.displays())} "
                f"hotkeys={caps.symbolic_hotkeys} confirm={caps.confirm} screenshots={caps.screenshots}"
            )
        except Exception as exc:  # pragma: no cover - platform specific
            print(f"{name:8} error: {exc}")
    print(f"detected: {detected}")
    return 0


def cmd_models(args: argparse.Namespace) -> int:
    cfg = _default_config(args.config)
    if not cfg.models:
        print("(no models configured; default is the offline echo model)")
        return 0
    reg = ModelRegistry(cfg.models)
    for spec in reg.specs():
        marker = "*" if spec.id == cfg.default_model else " "
        print(
            f"{marker} {spec.id:16} provider={spec.provider:20} model={spec.model or '-'} url={spec.base_url or '-'}"
        )
    return 0


def _read_reply_text(args: argparse.Namespace) -> str:
    text = sys.stdin.read() if args.text is None else args.text
    if "\n" not in text and "\\n" in text:
        text = text.replace("\\n", "\n")
    return text


def cmd_parse(args: argparse.Namespace) -> int:
    text = _read_reply_text(args)
    pic = None
    if args.width and args.height:
        from .geometry import Picture

        pic = Picture(args.width, args.height)
    if args.strict:
        try:
            cmds = parse_commands(text, pic)
        except CommandError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        err = None
    else:
        cmds, err = parse_reply(text, pic)
    for c in cmds:
        print(json.dumps(c.__dict__, default=str))
    if err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    return 0


def cmd_exec(args: argparse.Namespace) -> int:
    cfg = _default_config(args.config)
    name = args.platform or cfg.platform or detect_platform()
    platform = get_platform(name)
    ex = DesktopExecutor(platform)
    text = _read_reply_text(args)
    pic = platform.picture() if hasattr(platform, "picture") else None
    cmds, err = parse_reply(text, pic)
    results = ex.execute_reply(cmds, pic)
    for r in results:
        status = "ok" if r.ok else "error"
        print(
            f"{status}\t{r.command.raw or r.command.name}\t{r.error or json.dumps(r.detail, default=str)}"
        )
    if err:
        print(f"parse error: {err}", file=sys.stderr)
    return 0 if all(r.ok for r in results) and not err else 1


def cmd_run(args: argparse.Namespace) -> int:
    cfg = _default_config(args.config)
    name = args.platform or cfg.platform or detect_platform()
    platform = get_platform(name)
    reg = ModelRegistry(cfg.models)
    model_id = args.model or cfg.default_model
    if model_id == "echo" and not any(m.id == "echo" for m in cfg.models):
        reg.register(ModelSpec(id="echo", provider="echo", extra={"reply": "move 0,0"}))
    store = TaskStore(cfg.store_path()) if args.persist else TaskStore(":memory:")
    events_printed = {"n": 0}

    def on_event(ev) -> None:
        if args.verbose:
            print(
                f"[{ev.type}] {json.dumps(ev.payload, default=str)[:300]}",
                file=sys.stderr,
            )
        events_printed["n"] += 1

    session = Session(
        model_id,
        config=cfg,
        platform=platform,
        registry=reg,
        store=store,
        on_event=on_event,
    )
    if args.prompt:
        try:
            results = session.send(args.prompt, max_steps=args.steps)
        except (ModelError, Exception) as exc:  # noqa: BLE001
            print(f"error: {exc}", file=sys.stderr)
            return 1
        for r in results:
            print(
                ("ok    " if r.ok else "error ")
                + (r.command.raw or r.command.name)
                + (("  " + r.error) if r.error else "")
            )
        return 0
    print(
        f"Scubadive ({name}, model={model_id}). Type a request, or :quit to exit.",
        file=sys.stderr,
    )
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        if line in (":quit", ":q", "quit", "exit"):
            break
        try:
            results = session.send(line, max_steps=args.steps)
        except ModelError as exc:
            print(f"model error: {exc}", file=sys.stderr)
            continue
        for r in results:
            print(
                ("ok    " if r.ok else "error ")
                + (r.command.raw or r.command.name)
                + (("  " + r.error) if r.error else "")
            )
        if session.stopped:
            break
    return 0


def cmd_prompt(args: argparse.Namespace) -> int:
    pic = None
    if args.width and args.height:
        from .geometry import Picture

        pic = Picture(args.width, args.height)
    print(build_system_prompt(picture_width=args.width, picture_height=args.height))
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from .server import serve

    cfg = _default_config(args.config)
    return serve(
        cfg,
        host=args.host or cfg.host,
        port=args.port or cfg.port,
        platform_name=args.platform,
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="scubadive",
        description="Clean-room Scubadive: computer-use agent with user-supplied models",
    )
    p.add_argument("--config", help="config file (JSON or TOML)")
    sub = p.add_subparsers(dest="command")

    sp = sub.add_parser("platforms", help="list platform backends")
    sp.set_defaults(func=cmd_platforms)

    sp = sub.add_parser("models", help="list configured models")
    sp.set_defaults(func=cmd_models)

    sp = sub.add_parser("parse", help="parse a reply into commands")
    sp.add_argument("text", nargs="?")
    sp.add_argument("--width", type=float)
    sp.add_argument("--height", type=float)
    sp.add_argument("--strict", action="store_true")
    sp.set_defaults(func=cmd_parse)

    sp = sub.add_parser("exec", help="execute a reply's commands")
    sp.add_argument("text", nargs="?")
    sp.add_argument("--platform")
    sp.set_defaults(func=cmd_exec)

    sp = sub.add_parser("run", help="run a 1-turn or interactive session")
    sp.add_argument("prompt", nargs="?")
    sp.add_argument("--model")
    sp.add_argument("--platform")
    sp.add_argument("--steps", type=int, default=1)
    sp.add_argument("--persist", action="store_true")
    sp.add_argument("--verbose", action="store_true")
    sp.set_defaults(func=cmd_run)

    sp = sub.add_parser("prompt", help="print the system prompt")
    sp.add_argument("--width", type=float)
    sp.add_argument("--height", type=float)
    sp.set_defaults(func=cmd_prompt)

    sp = sub.add_parser("serve", help="run the local HTTP engine")
    sp.add_argument("--host")
    sp.add_argument("--port", type=int)
    sp.add_argument("--platform")
    sp.set_defaults(func=cmd_serve)

    return p


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
