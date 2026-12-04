from pathlib import Path


def test_install_sop_documents_the_public_agent_contract():
    repository = Path(__file__).resolve().parents[1]
    readme = (repository / "README.md").read_text(encoding="utf-8")
    guide = (repository / "install.md").read_text(encoding="utf-8")

    for heading in (
        "## Standard CLI path",
        "## Host-side supplement",
        "## Manual host setup",
        "## Verify",
        "## Upgrade",
        "## Uninstall",
        "## Troubleshooting",
    ):
        assert heading in guide
    for heading in ("## Install and enable", "## Typed capabilities"):
        assert heading in readme
    for platform in ("Windows", "macOS", "Linux"):
        assert platform in guide
    for verb in ("install", "status", "verify", "uninstall", "upgrade"):
        assert "dcc-mcp-gimp %s" % verb in guide
    for flag in ("--json", "--yes", "--dry-run", "--dcc-path", "--python"):
        assert flag in guide
    assert "https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-gimp/main/install.md" in guide
    for document in (readme, guide):
        assert "dccmcp marketplace install dcc-mcp-gimp --reload" in document
        assert "dccmcp load-skill gimp-session --dcc-type gimp" in document
        assert "https://github.com/dcc-mcp/dcc-mcp-cli" in document
        assert "dcc-mcp-cli` as a compatibility alias" in document
        assert "dccmcp --version" in document
    assert "dccmcp list --dcc-type gimp" in readme
    assert "dccmcp list --dcc-type gimp" in guide
    assert "no-argument" in guide and "starts automatically" in guide
    assert "invoke `python-fu-dcc-mcp-gimp-bridge`" not in guide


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
