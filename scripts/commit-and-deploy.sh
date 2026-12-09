#!/usr/bin/env bash

set -euo pipefail

usage() {
  echo "Usage: $0 [--quiet] [--skip-tests] \"commit message\" <file> [file ...]" >&2
}

quiet=false
skip_tests=false
while (( $# )); do
  case "$1" in
    --quiet) quiet=true ;;
    --skip-tests) skip_tests=true ;;
    --) shift; break ;;
    *) break ;;
  esac
  shift
done

if "$quiet"; then
  # Keep verbose build/test output in a private log and pass through explicit options.
  release_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
  mkdir -p -- "$release_root/.runtime/releases"
  umask 077
  release_log=$(mktemp "$release_root/.runtime/releases/release.XXXXXXXX.log")
  echo "Release running; detailed log: $release_log"
  child_options=()
  if "$skip_tests"; then
    echo "Skipping pytest at explicit request."
    child_options+=(--skip-tests)
  fi
  exec python3 "$release_root/scripts/release-progress.py" --log "$release_log" -- bash "${BASH_SOURCE[0]}" "${child_options[@]}" -- "$@"
fi

if (( $# < 2 )); then
  usage
  exit 2
fi

message=$1
shift
files=("$@")

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo_dir=$(cd -- "$script_dir/.." && pwd)
cd "$repo_dir"

if [[ -z "$message" ]]; then
  echo "Commit message cannot be empty." >&2
  exit 2
fi

if ! git diff --cached --quiet; then
  echo "Refusing to continue because the Git index already contains staged changes." >&2
  exit 1
fi

for file in "${files[@]}"; do
  if [[ "$file" = /* || "$file" == ".." || "$file" == ../* || "$file" == */../* || "$file" == */.. ]]; then
    echo "Use a repository-relative file path without '..': $file" >&2
    exit 2
  fi
  if [[ -d "$file" && ! -L "$file" ]]; then
    echo "List files explicitly; directory paths are not accepted: $file" >&2
    exit 2
  fi
  if [[ ! -e "$file" ]] && git diff --quiet -- "$file"; then
    echo "File does not exist and is not a tracked deletion: $file" >&2
    exit 2
  fi
done

echo "Checking selected files..."
git diff --check -- "${files[@]}"
bash -n "$0"

if "$skip_tests"; then
  echo "Skipping pytest at explicit request."
else
  echo "Running tests..."
  release_test_data_dir=$(mktemp -d "${TMPDIR:-/tmp}/accounts-manager-release-tests.XXXXXX")
  trap 'rm -rf -- "$release_test_data_dir"' EXIT
  DATA_DIR="$release_test_data_dir" CONFIG_PATH="$repo_dir/config.example.yaml" ./.venv/bin/python -m pytest
fi

echo "Checking the local assistant bridge..."
if command -v codex >/dev/null && codex login status >/dev/null 2>&1; then
  ./scripts/start-codex-bridge.sh --restart
fi

echo "Committing selected files..."
git add -- "${files[@]}"
if git diff --cached --quiet; then
  echo "No selected changes to commit." >&2
  exit 1
fi
git commit -m "$message" -- "${files[@]}"

echo "Building and deploying Docker Compose services..."
# The helper runs docker compose up --build -d, health/version/source checks,
# and a reversible one-time handover from the legacy deployment name.
./.venv/bin/python scripts/deploy-accounts-manager.py "${files[@]}"
docker compose --project-name accounts-manager ps
echo "Committed $(git rev-parse --short HEAD) and deployed successfully."
