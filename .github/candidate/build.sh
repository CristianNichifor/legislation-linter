#!/usr/bin/env bash
# Build the four-act demo from the candidate commit, never an ambient corpus.
set -euo pipefail
root=$PWD
build=$(mktemp -d)
trap 'rm -rf -- "$build"' EXIT
git archive HEAD | tar -x -C "$build"
(
  cd "$build"
  endpoint=https://projects.cristian-nichifor.com/legislation-linter/api/rewrite
  grep -qF "$endpoint" app/index.html
  sed -i 's|https://projects\.cristian-nichifor\.com/legislation-linter/api/rewrite|https://projects-dev.cristian-nichifor.com/legislation-linter/api/rewrite|g' app/index.html
  "$root/.venv/bin/python" -m scripts.construieste_web --sursa fixturi
)
mkdir "$build/site"
mv "$build/web" "$build/site/legislation-linter"
printf '/ /legislation-linter/ 302\n' > "$build/site/_redirects"
python3 .github/candidate/package.py "$build/site" "${1:?output directory required}"
