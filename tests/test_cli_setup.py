import os

import pytest

from codexwright import __version__, cli

SKILLS = (
    "codexwright",
    "codexwright-build",
    "codexwright-eval",
    "codexwright-deploy",
    "codexwright-observe",
)
HOST_DIRS = {
    "codex": ".codex",
    "claude": ".claude",
    "opencode": ".config/opencode",
}
PROJECT_DIRS = {
    "codex": ".codex",
    "claude": ".claude",
    "opencode": ".opencode",
}


def _home(tmp_path, monkeypatch, *hosts):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    for host in hosts:
        (home / HOST_DIRS[host]).mkdir(parents=True, exist_ok=True)
    return home


def _skill_rel(name):
    return os.path.join("skills", name, "SKILL.md")


def _packaged_text(name="codexwright"):
    return (cli._packaged_skills()[name] / "SKILL.md").read_text(encoding="utf-8")


REFERENCES = ("recipes.md", "troubleshooting.md")


def test_installs_all_detected_hosts_user_and_project(tmp_path, monkeypatch):
    home = _home(tmp_path, monkeypatch, "codex", "claude", "opencode")
    assert cli.main(["setup"]) == 0
    for host in HOST_DIRS:
        for name in SKILLS:
            target = home / HOST_DIRS[host] / _skill_rel(name)
            assert target.read_text(encoding="utf-8") == _packaged_text(name), (host, name)
        for reference in REFERENCES:
            target = home / HOST_DIRS[host] / "skills" / "codexwright" / "references" / reference
            assert target.is_file(), (host, reference)

    project = tmp_path / "project"
    project.mkdir()
    for host in PROJECT_DIRS:
        (project / PROJECT_DIRS[host]).mkdir()
    assert cli.main(["setup", "--scope", "project", "--project", str(project)]) == 0
    for host, rel in PROJECT_DIRS.items():
        for name in SKILLS:
            target = project / rel / _skill_rel(name)
            assert target.read_text(encoding="utf-8") == _packaged_text(name), (host, name)
        assert (project / rel / "skills" / "codexwright" / "references" / "recipes.md").is_file(), host


def test_project_scope_requires_project(tmp_path, monkeypatch, capsys):
    _home(tmp_path, monkeypatch, "codex")
    assert cli.main(["setup", "--scope", "project"]) == 2
    assert "--project" in capsys.readouterr().err


def test_second_run_is_unchanged(tmp_path, monkeypatch, capsys):
    _home(tmp_path, monkeypatch, "codex")
    assert cli.main(["setup"]) == 0
    capsys.readouterr()
    assert cli.main(["setup"]) == 0
    assert "unchanged" in capsys.readouterr().out


def test_setup_prints_apply_enabled_mcp_config(tmp_path, monkeypatch, capsys):
    _home(tmp_path, monkeypatch, "codex")
    assert cli.main(["setup"]) == 0
    out = capsys.readouterr().out
    assert "codexwright.mcp_server" in out
    assert "CODEXWRIGHT_ALLOW_APPLY" in out


def test_no_overwrite_without_force(tmp_path, monkeypatch, capsys):
    home = _home(tmp_path, monkeypatch, "codex")
    target = home / HOST_DIRS["codex"] / _skill_rel("codexwright")
    target.parent.mkdir(parents=True)
    target.write_text("DIFFERENT\n", encoding="utf-8")

    assert cli.main(["setup", "--host", "codex"]) == 0
    assert target.read_text(encoding="utf-8") == "DIFFERENT\n"
    assert "skipped" in capsys.readouterr().out

    assert cli.main(["setup", "--host", "codex", "--force"]) == 0
    assert target.read_text(encoding="utf-8") == _packaged_text()


def test_update_refreshes_installed_hosts(tmp_path, monkeypatch):
    home = _home(tmp_path, monkeypatch, "codex", "claude")
    target = home / HOST_DIRS["codex"] / _skill_rel("codexwright")
    target.parent.mkdir(parents=True)
    target.write_text("OLD\n", encoding="utf-8")
    assert cli.main(["update"]) == 0
    assert target.read_text(encoding="utf-8") == _packaged_text()
    assert not (home / HOST_DIRS["claude"] / _skill_rel("codexwright")).exists()


def test_dry_run_writes_nothing(tmp_path, monkeypatch):
    home = _home(tmp_path, monkeypatch, "codex")
    target = home / HOST_DIRS["codex"] / _skill_rel("codexwright")
    assert cli.main(["setup", "--dry-run"]) == 0
    assert not target.exists()
    assert not (home / HOST_DIRS["codex"] / "skills" / "codexwright" / "references").exists()
    assert not (home / HOST_DIRS["codex"] / _skill_rel("codexwright-eval")).exists()


def test_force_host_creates_missing_config_dir(tmp_path, monkeypatch):
    home = _home(tmp_path, monkeypatch)  # no config dirs detected
    assert cli.main(["setup", "--host", "codex"]) == 0
    for name in SKILLS:
        assert (home / HOST_DIRS["codex"] / _skill_rel(name)).exists(), name
    assert (home / HOST_DIRS["codex"] / "skills" / "codexwright" / "references" / "troubleshooting.md").exists()


def test_info_reports_version(tmp_path, monkeypatch, capsys):
    _home(tmp_path, monkeypatch, "codex")
    cli.main(["setup"])
    capsys.readouterr()
    assert cli.main(["info"]) == 0
    out = capsys.readouterr().out
    assert __version__ in out
    for name in SKILLS:
        assert f"{name}: current" in out, name


def test_info_flags_stale_reference(tmp_path, monkeypatch, capsys):
    home = _home(tmp_path, monkeypatch, "codex")
    assert cli.main(["setup"]) == 0
    reference = home / HOST_DIRS["codex"] / "skills" / "codexwright" / "references" / "recipes.md"
    reference.write_text("DIFFERENT\n", encoding="utf-8")
    capsys.readouterr()
    assert cli.main(["info"]) == 0
    assert "codexwright: stale" in capsys.readouterr().out


def test_setup_skips_symlinked_skill_directory(tmp_path, monkeypatch, capsys):
    home = _home(tmp_path, monkeypatch, "codex")
    outside = tmp_path / "outside"
    outside.mkdir()
    skill_dir = home / HOST_DIRS["codex"] / "skills" / "codexwright"
    skill_dir.parent.mkdir(parents=True)
    skill_dir.symlink_to(outside, target_is_directory=True)

    assert cli.main(["setup", "--host", "codex"]) == 0
    assert not list(outside.iterdir())
    assert "symlink" in capsys.readouterr().out


def test_no_builder_operation_subcommands(tmp_path, monkeypatch, capsys):
    _home(tmp_path, monkeypatch)
    assert cli.main([]) == 0
    out = capsys.readouterr().out
    assert "MCP-only" in out
    for command in ("setup", "update", "info", "review"):
        assert command in out
    with pytest.raises(SystemExit):
        cli.main(["build"])


def test_review_requires_an_interactive_terminal(tmp_path, capsys):
    assert cli.main(["review", "--home", str(tmp_path / "state")]) == 2
    assert "interactive terminal" in capsys.readouterr().err
