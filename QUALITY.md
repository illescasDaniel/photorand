# Quality checks

Run from the repository root with Python 3.11 or newer:

```bash
python -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
bash scripts/quality/checks.sh
```

The gate requires Bash, `flock`, ShellCheck and shfmt; the complete shell gate runs on Linux. Use `bash scripts/quality/checks.sh --fix` for local Ruff/shfmt fixes. CI ignores `--fix`. Caches, logs and build environments stay under the ignored `.quality/` directory. No research or photo-cache files are formatted or modified.

The gate checks Ruff lint/format (including security and bug rules), shell lint/format, strict basedpyright on source and tests, installed dependency advisories, and wheel/source builds. The package check allows only release files, rejects RAW/cache content, requires `py.typed`, installs the built wheel into an isolated folder and imports that installation in an isolated Python invocation. Importing directly from a wheel ZIP is not a substitute for testing installation; in particular, older Python versions handle namespace packages differently in ZIPs. The source archive deliberately excludes research, design, tests and local datasets. Building the wheel from the source archive checks that the archive contains its build inputs.

Verification runs independent checks concurrently and preserves every failure status; pytest starts after they pass. A lock prevents overlapping gates. Tests use two workers and a 60-second per-test timeout. Local runs use testmon and failed-first ordering; CI always runs the full suite with coverage. The test process group has 900-second wall and 180-second output-stall limits, configurable through `LIB_PYTEST_WALL_SECONDS` and `LIB_PYTEST_STALL_SECONDS`.

GitHub workflows configure Python 3.11–3.15 with LFS test fixtures, read-only repository permissions, commit-pinned actions, dependency audits, secret scanning and weekly Dependabot updates. These workflows have **not run on GitHub**; pushing has not been authorized. Dependencies remain version ranges rather than a reproducible lockfile. Local results describe the installed versions only, and the dependency audit is a point-in-time advisory check.

## Version-2 checks on 2026-12-06

Six final local gates passed, each with 178 tests and 92% line coverage: Python3.11–3.15 plus the cryptography50.0.2 minimum. See the [complete v2 validation record](docs/validation-v2.md) and [version/source manifest](research/photorand-validation/results/v2_python_matrix.json). Historical evidence below predates the secure redesign.

## Historical pre-redesign checks on 2026-12-06

- Python 3.11.18, 3.12.13, 3.13.18, 3.14.10 and 3.15.1: complete local gate passed on each, with 123 tests and 92% line coverage. See [matrix evidence](research/photorand-validation/results/hardening_python_matrix.json) and the [3.15 gate output](research/photorand-validation/results/hardening_quality_gate.txt). This verifies local interpreters; hosted GitHub runner behavior remains untested. Strict typing uses the configured Python 3.11 target and repository `.venv` for import resolution in every run.
- Both wheel and source archive passed content checks; imports came from the built wheel.
- A logging regression first failed on inherited verbose output, then passed after quiet CLI setup was made to reset the logging level. Logs: [before](research/photorand-validation/results/hardening_logger_red.txt), [after, full gate](research/photorand-validation/results/hardening_quality_gate.txt).
- Watchdog smoke checks propagated exit 7 and returned 124 for both a silent stall and a continuously printing process exceeding its wall limit.
- An injected Ruff exit 23 caused gate exit 1 even when other checks succeeded.
- Local Gitleaks found no matches in 23 existing commits and 176 eligible working-tree files (6.66 MB). The working-tree scan excluded symlinks, ignored caches and files larger than 2 MB; it is not an exhaustive binary-data scan or a guarantee of no secrets.

These checks do not establish camera entropy, cryptographic certification, or cryptographic certification of the generator. See [hardening status](HARDENING.md) and [security guidance](SECURITY.md).
