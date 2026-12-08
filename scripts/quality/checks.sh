#!/usr/bin/env bash
# Verify the active project only; historical research and local photo caches are excluded.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
mkdir -p .quality/tmp .quality/cache .quality/logs
exec 9>.quality-gate.lock
flock -n 9 || {
	printf 'Another quality gate is running.\n' >&2
	exit 1
}
export TMPDIR="$PWD/.quality/tmp" PIP_CACHE_DIR="$PWD/.quality/cache/pip"
export XDG_CACHE_HOME="$PWD/.quality/cache" PYTHONPATH="$PWD/src"
export PYTHONUNBUFFERED=1
python_bin="${QUALITY_PYTHON:-$PWD/.venv/bin/python}"
fix=false
if [[ ${1:-} == --fix ]]; then
	if [[ ${CI:-false} != true ]]; then fix=true; fi
	shift
fi
if [[ $# != 0 ]]; then
	printf 'Usage: %s [--fix]\n' "$0" >&2
	exit 2
fi
mapfile -d '' shells < <(find scripts examples -type f -name '*.sh' -print0)
ruff() {
	if "$fix"; then
		"$python_bin" -m ruff check --fix src tests scripts examples/*.py || return
		"$python_bin" -m ruff format src tests scripts examples/*.py
	else
		"$python_bin" -m ruff check src tests scripts examples/*.py || return
		"$python_bin" -m ruff format --check src tests scripts examples/*.py
	fi
}
shells() {
	if "$fix"; then shfmt -w -i 0 -ci "${shells[@]}" || return; else shfmt -d -i 0 -ci "${shells[@]}" || return; fi
	shellcheck "${shells[@]}"
}
types() { "$python_bin" -m basedpyright; }
audit() { "$python_bin" -m pip_audit --progress-spinner off --timeout 30; }
package() {
	local destination
	destination=$(mktemp -d "$PWD/.quality/package.XXXXXX")
	"$python_bin" -m build --outdir "$destination" || return
	"$python_bin" scripts/quality/package_check.py "$destination"
}
steps=(ruff shells types audit package)
status=0
if "$fix"; then
	for step in "${steps[@]}"; do "$step" || status=1; done
else
	pids=()
	for step in "${steps[@]}"; do
		("$step" >".quality/logs/$step.txt" 2>&1) &
		pids+=("$!")
	done
	for index in "${!pids[@]}"; do
		wait "${pids[$index]}" || status=1
		printf '\n%s\n' "--- ${steps[$index]} ---"
		cat ".quality/logs/${steps[$index]}.txt"
	done
fi
if [[ $status != 0 ]]; then exit "$status"; fi
pytest_args=(-m pytest tests -n 2 --dist loadfile --timeout=60 --timeout-method=thread)
if [[ ${CI:-false} == true ]]; then
	pytest_args+=(--cov=photorand --cov-report=term-missing --cov-report=xml:.quality/coverage.xml)
else
	pytest_args+=(--testmon --ff)
fi
"$python_bin" scripts/quality/watchdog.py "$python_bin" "${pytest_args[@]}"
