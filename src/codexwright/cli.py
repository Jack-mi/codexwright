"""Setup-only console entry point.

This CLI installs the packaged Skill and reports status. All builder
lifecycle operations (build, edit, verify, apply, ...) remain MCP-only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

from . import __version__

HOSTS = ("codex", "claude", "opencode")

_USER_CONFIG_DIRS = {
    "codex": Path(".codex"),
    "claude": Path(".claude"),
    "opencode": Path(".config", "opencode"),
}
_PROJECT_CONFIG_DIRS = {
    "codex": Path(".codex"),
    "claude": Path(".claude"),
    "opencode": Path(".opencode"),
}

_STATUS_ORDER = ("installed", "updated", "unchanged", "skipped",
                 "would install", "would update")


def _packaged_skills() -> dict[str, Path]:
    root = Path(__file__).resolve().parent / "skill"
    return {path.parent.name: path.parent for path in sorted(root.glob("*/SKILL.md"))}


def _read_packaged_skills() -> dict[str, str]:
    return {name: (path / "SKILL.md").read_text(encoding="utf-8")
            for name, path in _packaged_skills().items()}


def _skill_files(directory: Path) -> dict[Path, str]:
    return {path.relative_to(directory): path.read_text(encoding="utf-8")
            for path in sorted(directory.rglob("*.md"))}


def _skill_version(text: str) -> str:
    match = re.search(r'^version:\s*"?([^"\n]+)"?\s*$', text, re.MULTILINE)
    return match.group(1).strip() if match else "unknown"


def _config_dir(host: str, scope: str, project: str | None) -> Path:
    if scope == "project":
        return Path(project) / _PROJECT_CONFIG_DIRS[host]
    return Path.home() / _USER_CONFIG_DIRS[host]


def _target_dir(host: str, scope: str, project: str | None, name: str) -> Path:
    return _config_dir(host, scope, project).joinpath("skills", name)


def _has_symlink(path: Path, boundary: Path) -> bool:
    current = path
    while True:
        if current.is_symlink():
            return True
        if current == boundary or current == current.parent:
            return False
        current = current.parent


def _detected_hosts(scope: str, project: str | None) -> list[str]:
    return [host for host in HOSTS if _config_dir(host, scope, project).is_dir()]


def _resolve_hosts(requested, scope: str, project: str | None) -> list[str]:
    if not requested:
        return _detected_hosts(scope, project)
    chosen = set()
    for item in requested:
        chosen.update(HOSTS if item == "all" else (item,))
    return [host for host in HOSTS if host in chosen]


def _write_atomic(target: Path, content: str) -> None:
    parent = target.parent
    if parent.is_symlink():
        raise OSError("parent directory is a symlink")
    parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(parent))
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, 0o644)
        os.replace(temporary, target)
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def _install_one(target: Path, content: str, *, force: bool, dry_run: bool):
    if target.is_symlink():
        return "skipped", f"{target} (symlink)"
    try:
        existing = target.read_text(encoding="utf-8") if target.exists() else None
    except OSError as exc:
        return "skipped", f"{target} ({exc})"
    if existing == content:
        return "unchanged", str(target)
    status = "would install" if existing is None else "would update"
    if existing is not None and not force:
        status = "skipped"
        label = f"{target} (exists; use --force)"
    else:
        label = str(target)
    if dry_run:
        return status, label
    if status == "skipped":
        return status, label
    try:
        _write_atomic(target, content)
    except OSError as exc:
        return "skipped", f"{target} ({exc})"
    return ("installed" if existing is None else "updated"), str(target)


def _validated_project(args):
    if args.scope != "project":
        return None
    if not args.project:
        print("error: --project PATH is required for --scope project", file=sys.stderr)
        return ""
    project = Path(args.project).expanduser()
    if not project.is_dir():
        print(f"error: project directory not found: {project}", file=sys.stderr)
        return ""
    return str(project)


def _print_results(command: str, scope: str, results, dry_run: bool) -> None:
    heading = f"codexwright {command} ({scope} scope)"
    if dry_run:
        heading += " [dry run]"
    print(heading)
    for status in _STATUS_ORDER:
        paths = [label for state, label in results if state == status]
        if not paths:
            continue
        print(f"  {status}:")
        for label in paths:
            print(f"    - {label}")


def _print_next_steps() -> None:
    interpreter = os.path.abspath(sys.executable)
    config = {"mcpServers": {"codexwright": {"command": interpreter,
                                             "args": ["-m", "codexwright.mcp_server"],
                                             "env": {"CODEXWRIGHT_ALLOW_APPLY": "1"}}}}
    print("\nNext steps:")
    print("  1. Point your MCP client at the private codexwright interpreter:")
    print("     " + json.dumps(config))
    print("  2. Call codexwright_preflight from your agent chat before first use.")
    print("  3. If the host has no form approval, run `codexwright review` in your own terminal.")


def _run(args, *, force: bool) -> int:
    project = _validated_project(args)
    if project == "":
        return 2
    skills = _read_packaged_skills()
    if force and not args.hosts:
        installed = [h for h in HOSTS
                     if any(_target_dir(h, args.scope, project, n).exists() for n in skills)]
        hosts = installed or _detected_hosts(args.scope, project)
    else:
        hosts = _resolve_hosts(args.hosts, args.scope, project)
    if not hosts:
        print("No host configuration directories detected. "
              "Use --host codex|claude|opencode|all to force installation.")
        return 0
    results = []
    for host in hosts:
        for name, directory in _packaged_skills().items():
            target_dir = _target_dir(host, args.scope, project, name)
            if _has_symlink(target_dir, _config_dir(host, args.scope, project)):
                results.append((host, "skipped", f"{target_dir} (symlink)"))
                continue
            for relative, content in _skill_files(directory).items():
                results.append((host,) + _install_one(
                    target_dir / relative, content,
                    force=force, dry_run=args.dry_run,
                ))
    flat = [(status, label) for _, status, label in results]
    _print_results("update" if force else "setup", args.scope, flat, args.dry_run)
    if not args.dry_run:
        _print_next_steps()
    return 0


def _cmd_info(args) -> int:
    skills = _read_packaged_skills()
    state_home = Path(os.environ.get("CODEXWRIGHT_HOME")
                      or os.environ.get("BUILD_MAS_HOME")
                      or Path.home() / ".local/share/codexwright").expanduser()
    print(f"codexwright {__version__}")
    print(f"package: {Path(__file__).resolve().parent}")
    print(f"state home: {state_home}")
    versions = sorted({_skill_version(text) for text in skills.values()})
    print(f"skill: {', '.join(versions)}")
    print("review: run `codexwright review` in an interactive terminal")
    print("hosts (user scope):")
    for host in HOSTS:
        print(f"  {host}:")
        for name, directory in _packaged_skills().items():
            target = _target_dir(host, "user", None, name)
            if target.is_symlink() or (target / "SKILL.md").is_symlink():
                status = "symlinked"
            elif not (target / "SKILL.md").exists():
                status = "not installed"
            else:
                try:
                    files = _skill_files(directory)
                    status = "current" if all(
                        (target / relative).read_text(encoding="utf-8") == content
                        for relative, content in files.items()
                    ) else "stale"
                except FileNotFoundError:
                    status = "stale"
                except OSError:
                    status = "unreadable"
            print(f"    {name}: {status} ({target})")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="codexwright",
        description="Install and inspect the codexwright Skill. "
                    "Builder operations are MCP-only.",
    )
    subparsers = parser.add_subparsers(dest="command")

    def add_common(sub):
        sub.add_argument("--host", dest="hosts", action="append",
                         choices=[*HOSTS, "all"],
                         help="host to target (repeatable); omit to install detected hosts")
        sub.add_argument("--scope", choices=["user", "project"], default="user")
        sub.add_argument("--project", help="project root; required for --scope project")
        sub.add_argument("--dry-run", action="store_true")

    setup = subparsers.add_parser("setup", help="install the packaged Skill")
    add_common(setup)
    setup.add_argument("--force", action="store_true",
                       help="overwrite an existing Skill with different content")

    update = subparsers.add_parser("update", help="force-refresh installed Skills")
    add_common(update)

    review = subparsers.add_parser("review", help="serve the local human review dashboard")
    review.add_argument("--port", type=int, default=0, help="127.0.0.1 port; 0 picks a free port")
    review.add_argument("--home", default=None, help="codexwright state directory")
    review.add_argument("--open", action="store_true", help="open the dashboard in the default browser")

    subparsers.add_parser("info", help="print version, paths, and host status")
    return parser


def main(argv=None) -> int:
    parser = _build_parser()
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        parser.print_help()
        print("\nBuilder operations (build, edit, plan, verify, apply, ...) are MCP-only; "
              "use the codexwright MCP server.")
        return 0
    args = parser.parse_args(argv)
    if args.command == "setup":
        return _run(args, force=args.force)
    if args.command == "update":
        return _run(args, force=True)
    if args.command == "review":
        from .review_server import serve
        from .service import BuildService
        try:
            serve(BuildService(args.home), port=args.port, open_browser=args.open)
        except RuntimeError:
            return 2
        return 0
    if args.command == "info":
        return _cmd_info(args)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
