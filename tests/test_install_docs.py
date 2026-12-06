from pathlib import Path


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
        assert "dcc-mcp-gimp %s" % verb in guide
    for flag in ("--json", "--yes", "--dry-run", "--dcc-path", "--python"):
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
    assert readme.index("## Install and enable") < readme.index("pip install dcc-mcp-gimp")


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


def test_catalog_plan_is_verified_before_execute():
    repository = Path(__file__).resolve().parents[1]
    readme = (repository / "README.md").read_text(encoding="utf-8")
    guide = (repository / "install.md").read_text(encoding="utf-8")

    for document in (readme, guide):
        # The catalog is published separately and may lag a release. The docs
        # must tell users to check the resolved plan before --execute.
        assert "adapter.version" in document
        assert "adapter.min_core_version" in document
        assert "adapter.install.instructions_url" in document
        assert "0.6.1" in document
        assert "0.22.2" in document
        assert "main/install.md" in document
        assert "--execute" in document
    # The plan preview is read-only; the wheel stays a verifiable fallback.
    assert "changes no local state" in readme
    assert "changes no local state" in guide
    # The CLI path must stage the host plug-in, not just install the package.
    cli_path = guide.split("## Standard CLI path")[1].split("## Host-side supplement")[0]
    assert "dcc-mcp-gimp install --yes --json" in cli_path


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
    assert "dcc-mcp-gimp install --dry-run --json" in skill
    assert "verify.directly_usable: true" in skill
    assert "exit 50" in skill
