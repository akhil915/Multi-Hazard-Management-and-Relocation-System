#!/usr/bin/env bash
set -euo pipefail

database_path="backend/data/india_wide/india.sqlite3"

# Render may check out the Git LFS pointer instead of the database itself.
if ! head -c 15 "$database_path" | grep -q '^SQLite format 3'; then
  version="3.7.1"
  temp_dir="$(mktemp -d)"
  trap 'rm -rf "$temp_dir"' EXIT
  archive="$temp_dir/git-lfs.tar.gz"

  curl -fsSL \
    "https://github.com/git-lfs/git-lfs/releases/download/v${version}/git-lfs-linux-amd64-v${version}.tar.gz" \
    -o "$archive"
  tar -xzf "$archive" -C "$temp_dir"
  git_lfs="$(find "$temp_dir" -type f -name git-lfs -print -quit)"
  if [[ -z "$git_lfs" ]]; then
    echo "Could not find the Git LFS executable in its release archive." >&2
    exit 1
  fi

  chmod +x "$git_lfs"
  export PATH="$(dirname "$git_lfs"):$PATH"
  git lfs pull --include="$database_path"
fi

python -m pip install -r requirements.txt

if ! head -c 15 "$database_path" | grep -q '^SQLite format 3'; then
  echo "The India dataset did not download as a valid SQLite database." >&2
  exit 1
fi
