#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# != 1 || ! -f $1 || $1 != *.gpkg ]]; then
  echo "Usage: $0 /path/to/family-tree.gpkg" >&2
  exit 1
fi
input=$(realpath "$1")
[[ $input != *:* ]] || { echo "Paths containing ':' are not supported." >&2; exit 1; }
if [[ -n $(docker compose ps --status running -q grampsweb worker https) ]]; then
  echo "Stop the Gramps stack before importing: docker compose --profile https stop" >&2
  exit 1
fi
docker compose run --rm --no-deps --entrypoint python \
  -v "$input:/import/package.gpkg:ro" \
  -v "$PWD/scripts/import-package.py:/import/import-package.py:ro" \
  grampsweb /import/import-package.py /import/package.gpkg
