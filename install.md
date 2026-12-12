# Install DCC Buddy for GIMP

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dcc-buddy-gimp-icon-dark.svg">
  <img align="right" src="docs/assets/dcc-buddy-gimp-icon.svg" width="32" height="32" alt="">
</picture>

This is the canonical Install SOP v1 guide for `dcc-mcp-gimp`. The raw URL for
agent catalogs is:

```text
https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-gimp/main/install.md
```

## Requirements

- GIMP 3.x installed locally.
- Python 3.9 or newer with `dcc-mcp-gimp` and a compatible
  `dcc-mcp-core` installed.
- Permission to write the current user's GIMP 3 plug-in profile.

The installer supports Windows, macOS, and Linux. Default plug-in profiles are:

| Platform | Default profile |
| --- | --- |
| Windows | `%APPDATA%\GIMP\3.0\plug-ins` |
| macOS | `~/Library/Application Support/GIMP/3.0/plug-ins` |
| Linux | `${XDG_CONFIG_HOME:-~/.config}/GIMP/3.0/plug-ins` |

GIMP 2.x is not supported. The installer rejects an unsupported host version
before creating or changing a profile.

## Supported versions

| Component | Supported |
| --- | --- |
| GIMP | 3.x |
| Python | 3.9+ |
| `dcc-mcp-core` | 0.22.2 or newer, below 1.0 |

When `--python` is omitted, the installer checks for a Python executable next
to GIMP and then falls back to the interpreter running the CLI. Set
`DCC_MCP_INSTALL_PYTHON` or pass `--python` to choose explicitly.

## Standard CLI path

The DCC Buddy CLI is the standard catalog, skill-loading, discovery, and
tool-call surface. Install the official `dccmcp` executable from the
[DCC Buddy CLI distribution](https://github.com/dcc-mcp/dcc-mcp-cli). Older
installations may provide `dcc-mcp-cli` as a compatibility alias; use the same
arguments with whichever name is available. Review the installer before
running it, then confirm the executable:

```sh
curl -fL https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-cli/main/scripts/install-cli.sh -o install-cli.sh
cat install-cli.sh
sh ./install-cli.sh
# The standalone installer puts dccmcp in ~/.local/bin by default.
export PATH="$HOME/.local/bin:$PATH"  # or the directory set by DCC_MCP_INSTALL_DIR
dccmcp --version
```

Persist that directory in your shell profile (for example `~/.bashrc` or
`~/.zshrc`) so `dccmcp` is available in later sessions. On Windows, use the
official PowerShell installer:

```powershell
Invoke-WebRequest https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-cli/main/scripts/install-cli.ps1 -OutFile .\install-cli.ps1
Get-Content -Raw .\install-cli.ps1
& .\install-cli.ps1
```

The PowerShell installer updates only the user PATH and does not change the
current process. **Open a new terminal** before running any `dccmcp` command,
or add the install directory to the current session first:

```powershell
$env:Path = "$env:LOCALAPPDATA\dcc-mcp\bin;$env:Path"
dccmcp --version
```

On macOS you can use `brew tap dcc-mcp/tap && brew install dccmcp`.

The `install` command installs the adapter package from the catalog. The plan
is a preview: it does not install the adapter, but it may refresh and cache the
signed catalog. Review it before executing. Pin the version so a stale catalog
cannot silently select an older build:

```bash
dccmcp install --dcc-type gimp --version 0.6.1 --json    # review the plan and next_steps
dccmcp install --dcc-type gimp --version 0.6.1 --python /path/to/python --execute
```

Check `adapter.version` (`0.6.1`), `adapter.min_core_version` (`0.22.2`) and
`adapter.install.instructions_url` in the returned plan. The catalog publishes
that runbook as an **immutable commit-pinned raw URL** (for example
`.../dcc-mcp-gimp/<sha>/install.md`), not a `main` URL; use the URL returned in
the plan as the authoritative host-setup runbook. `--version 0.6.1` succeeds
only when the selected catalog contains that release. If the catalog still
offers an older build, the command fails instead of installing it; use the
wheel supplement below to install the pinned 0.6.1 wheel with your chosen
interpreter.

`marketplace install` installs a skill package only; it does **not** install
the GIMP adapter. Use `dccmcp install --dcc-type gimp` for the adapter itself.

Installing the adapter package does not stage the GIMP host plug-in. Invoke
the installer with the **same Python interpreter** used above: the `-m
dcc_mcp_gimp` form avoids a console script from another environment, and
`--python` pins the interpreter preflight so a companion Python beside the GIMP
executable cannot be selected instead. Set `DCC_MCP_GIMP_ALLOWED_ROOTS`, restart
GIMP so its persistent bridge starts, and start the adapter. Complete any
additional steps returned in `next_steps`. Open and save requests are rejected
until at least one allowed file root is configured. See
[Manual path](#manual-path) for staging details and host overrides:

```bash
/path/to/python -m dcc_mcp_gimp install --yes --json --python /path/to/python --dcc-path /path/to/gimp-3.0
```

Once GIMP and the adapter are running, load the bundled skill and confirm
discovery through the CLI:

```bash
dccmcp load-skill gimp-session --dcc-type gimp
dccmcp search --dcc-type gimp
dccmcp search --query "gimp image" --dcc-type gimp
```

If discovery still shows the previous tool set, restart the adapter or GIMP
and re-run the discovery commands.

## Host-side supplement

The following path is for Python-only or host-side environments that do not
use the shared CLI. It stages the GIMP plug-in and receipt but does not install
the `dccmcp` control plane or register the adapter in the CLI catalog. Install
the pinned wheel into the exact interpreter that will run the adapter, using
that interpreter's `python -m pip` rather than a bare `pip` from another
environment:

```bash
/path/to/python -m pip install "dcc-mcp-gimp==0.6.1"
```

Use the same interpreter for every lifecycle command below. The `-m
dcc_mcp_gimp` form avoids a bare `dcc-mcp-gimp` console script resolving to a
different environment; keep `--python` so interpreter preflight uses that same
interpreter instead of a companion Python next to GIMP:

```bash
/path/to/python -m dcc_mcp_gimp status --json --python /path/to/python --dcc-path /path/to/gimp-3.0
/path/to/python -m dcc_mcp_gimp install --dry-run --json --python /path/to/python --dcc-path /path/to/gimp-3.0
```

Apply the plan non-interactively:

```bash
/path/to/python -m dcc_mcp_gimp install --yes --json --python /path/to/python --dcc-path /path/to/gimp-3.0
```

The JSON report uses schema version `1`. Exit codes are stable:

| Code | Meaning |
| ---: | --- |
| 0 | Operation completed successfully |
| 10 | Host, version, interpreter, profile, or receipt preflight failed |
| 20 | The bundled plug-in artifact could not be acquired |
| 30 | Install, upgrade, rollback, or uninstall failed |
| 40 | Artifact, import, or readiness verification failed |
| 50 | GIMP restart or lock release is required |

Exit `50` after a first install means the staged files and receipt were
committed, but live readiness still requires the host steps in
`next_steps[]`. Those steps launch a new selected GIMP instance, start the
adapter with the exact selected Python interpreter, and run the context-bound
verification command. Do not treat installed files alone as usable.

## Manual path

The standard command automates plug-in registration by staging the bundled
script into GIMP's profile, moving an existing version to an adjacent backup,
and committing the replacement and receipt. It never deletes the active
plug-in before a staged replacement is available.

If GIMP is outside normal locations, provide the executable or application
bundle with `--dcc-path`. Invoke the module through the adapter interpreter
(`/path/to/python -m dcc_mcp_gimp`) rather than relying on a console script on
`PATH`, which may point at a different environment. The selected host path and
interpreter are recorded in the plan and receipt.

Set allowed file roots before starting the bridge. Use `;` between roots on
Windows and `:` on macOS or Linux:

```bash
export DCC_MCP_GIMP_ALLOWED_ROOTS=/absolute/project/root
```

Restart GIMP so it discovers the plug-in. The registered no-argument
`python-fu-dcc-mcp-gimp-bridge` persistent procedure starts automatically.
Use the exact commands returned in `next_steps[]`; they start a new selected
host instance, start the adapter with the selected interpreter, and then verify
it. The adapter command has this form:

```bash
/path/to/python -m dcc_mcp_gimp
```

The pinned 3.0.8-1 AppImage CI job verifies the official download checksum,
host version, packaged plug-in syntax, and executable bit.
It does not load or register the plug-in. It does not exercise automatic
persistent-procedure startup, start the bridge, or prove live readiness. Those
remain explicit real-host acceptance boundaries.

The plug-in and adapter authenticate through
`~/.dcc-mcp/gimp-bridge-token`. Never copy that token into commands, logs, or
issue reports.

## Verify

Standalone GIMP GUI adapters register as `gui`, not `per-dcc-sidecar`.
Verification loads the bundled `gimp-session` skill, calls its typed status
tool, and waits for that call's own Core job when execution is asynchronous.
Pending job acceptance is not readiness. Per-DCC sidecars still use Core's
dispatch-readiness helper; both paths retain the same host identity checks.

With GIMP, its automatically started persistent bridge, and the adapter
running:

```bash
/path/to/python -m dcc_mcp_gimp verify --json --python /path/to/python --dcc-path /path/to/gimp-3.0
```

Verification checks, in order:

1. The installed file manifest and version against the receipt and wheel.
2. Importability and version in the selected adapter interpreter.
3. Live readiness through the shared `gimp_session__get_status` probe, bound
   to the exact adapter instance, GIMP PID/start identity and executable,
   receipted plug-in module, version, and authenticated bridge endpoint.

Only `verify.directly_usable: true` proves the adapter is ready. A failed
report includes `failure_stage`, `failure_reason`, and structured
`next_steps[]`.

The receipt is stored at `~/.dcc-mcp/receipts/gimp.json`. This v1 contract
allows one receipted GIMP profile per user: if `--destination` selects a
different profile while that receipt exists, the operation fails closed with
exit `10` and leaves the existing profile untouched. `status --json`
classifies the selected profile as `fresh`, `current`, `upgrade`, `repair`, or
`partial`. The receipt binds the complete owned manifest and the plug-in entry
point executable bit (POSIX); a chmod-only drift is reported as `repair` or a
failed artifact verification.

Receipts created by an earlier v1 build that do not contain
`entry_point_executable` are treated as legacy and are never silently migrated:
`status` reports `repair` (exit `40`), `upgrade --yes` refuses replacement
(exit `30`), and `uninstall --yes` refuses deletion (exit `10`). Run a fresh
`install --yes` after reviewing the profile if the old installation is yours.
All lifecycle mutations re-check the selected profile and every receipted file
by physical identity immediately before changing or removing it; a pathname
or junction/symlink swap fails closed and leaves the foreign object untouched.

When an explicit `--instance-id` or `--host-pid` is supplied, the same values
are retained in the plan and emitted in the `verify-selected-gimp` command in
`next_steps[]`; execute that command verbatim.

## Upgrade

Upgrade the Python package first, inspect the plan, and then replace the
plug-in transactionally:

```bash
/path/to/python -m pip install --upgrade dcc-mcp-gimp
/path/to/python -m dcc_mcp_gimp upgrade --dry-run --json --python /path/to/python --dcc-path /path/to/gimp-3.0
/path/to/python -m dcc_mcp_gimp upgrade --yes --json --python /path/to/python --dcc-path /path/to/gimp-3.0
```

If replacement or receipt commit fails, the previous plug-in and receipt are
restored. A lock-related exit `50` leaves the current install in place; close
GIMP and retry.

## Uninstall

Close GIMP, inspect the uninstall plan, and remove only receipt-owned files:

```bash
/path/to/python -m dcc_mcp_gimp uninstall --dry-run --json --python /path/to/python --dcc-path /path/to/gimp-3.0
/path/to/python -m dcc_mcp_gimp uninstall --yes --json --python /path/to/python --dcc-path /path/to/gimp-3.0
```

Uninstall refuses to remove an unreceipted plug-in and preserves unrelated
files in the GIMP profile. Its validated recovery preserves owned bytes and
POSIX modes if cleanup fails. Run `install --yes` first to repair ownership.

## Troubleshooting

### Host not found or wrong version

Pass the real GIMP 3 executable or application bundle with `--dcc-path`.
`status --json` reports the detected executable and version. GIMP 2.x fails
preflight with exit `10`.

### Target Python or package metadata fails

Pass the interpreter that contains both `dcc-mcp-gimp` and a supported
`dcc-mcp-core` with `--python`. Use that same interpreter to run
`python -m pip install --upgrade dcc-mcp-gimp`.

### `partial`, `repair`, or stale version

`partial` means a plug-in or receipt exists without its matching owner.
`repair` means the receipt-owned files changed. `upgrade` means the intact
installed version is older than the wheel. Review `status --json`, then run
`install --yes` for partial/repair or `upgrade --yes` for upgrade.

### Restart required or Windows lock

Exit `50` is fail-closed. Close every GIMP process, wait for file handles to
release, and repeat the exact command. The installer uses the shared Core lock
inspection and removal contract and never falls back to delete-then-copy.

### Plug-in bootstrap failure inside GIMP

The plug-in records import and bridge-startup failures as JSON lines at
`~/.dcc-mcp/gimp-bootstrap-errors.jsonl`. Override the location with
`DCC_MCP_GIMP_BOOTSTRAP_ERRORS`. Run the diagnostic through the adapter
interpreter with
`/path/to/python -c "from dcc_mcp_gimp.install import doctor_main; doctor_main()"`
to see the latest captured error without exposing bridge credentials.

### Installed but not usable

Follow the returned commands to start a new selected GIMP instance, allow its
no-argument persistent bridge to start automatically, start the adapter with
the selected Python, and run `verify --json` again. Inspect
`verify.failure_stage`: `artifact` indicates files/receipt, `import` indicates
the selected Python, and `readiness` indicates the live host/bridge/adapter
path.
