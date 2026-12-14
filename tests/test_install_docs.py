from pathlib import Path


def _flat(text: str) -> str:
    """Collapse prose line wrapping so assertions match across documents."""
    return " ".join(text.split())


def test_install_sop_documents_the_public_agent_contract():
    repository = Path(__file__).resolve().parents[1]
    guide = (repository / "install.md").read_text(encoding="utf-8")

    for heading in (
        "## Requirements",
        "## Supported versions",
        "## Standard CLI path",
        "## Host-side supplement",
        "## Manual path",
        "## Verify",
        "## Upgrade",
        "## Uninstall",
        "## Troubleshooting",
    ):
        assert heading in guide
    for platform in ("Windows", "macOS", "Linux"):
        assert platform in guide
    for verb in ("install", "status", "verify", "uninstall", "upgrade"):
        assert "-m dcc_mcp_gimp %s" % verb in guide
    for flag in ("--json", "--yes", "--dry-run", "--dcc-path"):
        assert flag in guide
    assert "https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-gimp/main/install.md" in guide
    assert "no-argument" in guide and "starts automatically" in guide
    assert "invoke `python-fu-dcc-mcp-gimp-bridge`" not in guide


def test_standard_cli_path_uses_the_adapter_install_command():
    repository = Path(__file__).resolve().parents[1]
    readme = (repository / "README.md").read_text(encoding="utf-8")
    guide = (repository / "install.md").read_text(encoding="utf-8")

    for document in (readme, guide):
        # The catalog-backed install command installs the adapter; a marketplace
        # install only installs a skill package and must not be the adapter step.
        assert "dccmcp install --dcc-type gimp" in document
        assert "marketplace install dcc-mcp-gimp" not in document
        assert "dccmcp load-skill gimp-session --dcc-type gimp" in document
        # `list` has no --dcc-type option; `search` is the discovery surface.
        assert "dccmcp search --dcc-type gimp" in document
        assert "dccmcp list --dcc-type gimp" not in document
        assert "dccmcp --version" in document
        assert "https://github.com/dcc-mcp/dcc-mcp-cli" in document
        assert "dcc-mcp-cli` as a compatibility alias" in document
    # Allowed roots are required before open/save and appear in both paths.
    assert "DCC_MCP_GIMP_ALLOWED_ROOTS" in readme
    assert "DCC_MCP_GIMP_ALLOWED_ROOTS" in guide
    # The Unix installer places dccmcp outside the default PATH.
    assert 'export PATH="$HOME/.local/bin:$PATH"' in guide
    assert 'export PATH="$HOME/.local/bin:$PATH"' in readme
    # README makes the CLI the primary path and the wheel a supplement.
    assert readme.index("## Install and enable") < readme.index("dcc-mcp-gimp==0.6.1")


def test_windows_install_uses_the_official_powershell_installer():
    repository = Path(__file__).resolve().parents[1]
    readme = (repository / "README.md").read_text(encoding="utf-8")
    guide = (repository / "install.md").read_text(encoding="utf-8")

    for document in (readme, guide):
        # WinGet has no published DccMcp.DccMcpCli package; the official
        # standalone PowerShell installer is the supported Windows path.
        assert "winget install --id DccMcp.DccMcpCli --exact" not in document
        assert "scripts/install-cli.ps1" in document
        assert "Invoke-WebRequest" in document
        assert "& .\\install-cli.ps1" in document
        # The installer only updates the user PATH, not the current process.
        assert "Open a new terminal" in document
        assert "$env:LOCALAPPDATA\\dcc-mcp\\bin" in document


def test_catalog_plan_is_pinned_and_verified_before_execute():
    repository = Path(__file__).resolve().parents[1]
    readme = (repository / "README.md").read_text(encoding="utf-8")
    guide = (repository / "install.md").read_text(encoding="utf-8")

    for document in (readme, guide):
        # The catalog is published separately and may lag a release. Pin the
        # version and check the resolved plan before --execute.
        assert "dccmcp install --dcc-type gimp --version 0.6.1 --json" in document
        assert "adapter.version" in document
        assert "adapter.min_core_version" in document
        assert "adapter.install.instructions_url" in document
        assert "0.6.1" in document
        assert "0.22.2" in document
        assert "--version 0.6.1" in document
        assert "--execute" in document
        # The catalog's runbook is commit-pinned, not a moving main URL.
        assert "immutable commit-pinned" in document
        assert "commit-pinned raw URL" in document
        # The plan preview does not install, but may refresh the signed cache.
        assert "does not install the adapter" in _flat(document)
        assert "cache the signed catalog" in _flat(document)
    # The CLI path must stage the host plug-in via the selected interpreter,
    # with --python pinning preflight against a companion Python beside GIMP.
    cli_path = guide.split("## Standard CLI path")[1].split("## Host-side supplement")[0]
    assert (
        "/path/to/python -m dcc_mcp_gimp install --yes --json "
        "--python /path/to/python --dcc-path /path/to/gimp-3.0"
    ) in cli_path


def test_interpreter_bound_lifecycle_commands():
    repository = Path(__file__).resolve().parents[1]
    readme = (repository / "README.md").read_text(encoding="utf-8")
    guide = (repository / "install.md").read_text(encoding="utf-8")
    skill = (repository / "src/dcc_mcp_gimp/skills/gimp-session/SKILL.md").read_text(
        encoding="utf-8"
    )

    # A bare console script on PATH may resolve to a different environment.
    assert "/path/to/python -m pip install \"dcc-mcp-gimp==0.6.1\"" in guide
    assert "/path/to/python -m pip install \"dcc-mcp-gimp==0.6.1\"" in readme
    assert "bare `dcc-mcp-gimp` console script" in _flat(guide)
    assert "console script on `PATH`" in _flat(readme)
    assert (
        "<adapter-python> -m dcc_mcp_gimp install --dry-run --json "
        "--python <adapter-python>"
    ) in skill
    for document in (readme, guide):
        # Every module lifecycle command keeps --python for interpreter preflight.
        for line in document.splitlines():
            if "-m dcc_mcp_gimp " in line and line.lstrip().startswith("/path/to/python"):
                assert "--python /path/to/python" in line
        assert "-m dcc_mcp_gimp verify --json" in document
        assert "from dcc_mcp_gimp.install import doctor_main; doctor_main()" in document
        # No stale main-URL plan check survives.
        assert "adapter.install.instructions_url` resolve to" not in document


def test_pinned_appimage_job_states_its_actual_boundary():
    repository = Path(__file__).resolve().parents[1]
    workflow = (repository / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    guide = (repository / "install.md").read_text(encoding="utf-8")

    assert "Pinned AppImage packaging boundary (no plug-in load or readiness)" in workflow
    assert "does not load or register the plug-in" in guide


def test_core_floor_is_projected_into_public_install_surfaces():
    repository = Path(__file__).resolve().parents[1]
    pyproject = (repository / "pyproject.toml").read_text(encoding="utf-8")
    guide = (repository / "install.md").read_text(encoding="utf-8")
    skill = (repository / "src/dcc_mcp_gimp/skills/gimp-session/SKILL.md").read_text(
        encoding="utf-8"
    )

    assert "dcc-mcp-core>=0.22.2,<1.0.0" in pyproject
    assert "0.22.2 or newer, below 1.0" in guide
    assert "dcc-mcp-core 0.22.2+" in skill
    assert "-m dcc_mcp_gimp install --dry-run --json --python <adapter-python>" in skill
    assert "verify.directly_usable: true" in skill
    assert "exit 50" in skill
