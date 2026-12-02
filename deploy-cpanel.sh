#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")" && pwd)
source "$HOME/.intellipartners-deploy"
: "${WEB_ROOT:?}" "${API_ROOT:?}" "${APP_PYTHON:?}"
if [[ $# == 1 ]]; then
  repo=$1
  revision=$(cat "$repo/REVISION")
  bundle="$repo/dist"
else
  revision=$(git -C "$repo" rev-parse HEAD)
  bundle="$HOME/releases/$revision/dist"
fi
test -d "$WEB_ROOT" && test -d "$API_ROOT" || { echo "Check release directories"; exit 1; }
test -s "$bundle/index.html"
test -d "$bundle/assets"
test -s "$API_ROOT/.env"
test -x "$APP_PYTHON"
"$APP_PYTHON" -m pip install -r "$repo/api_backend/requirements.txt"
for file in app.py passenger_wsgi.py lead_jobs.py requirements.txt; do
  install -m 0644 "$repo/api_backend/$file" "$API_ROOT/$file.new"
  mv "$API_ROOT/$file.new" "$API_ROOT/$file"
done
mkdir -p "$API_ROOT/tmp"
touch "$API_ROOT/tmp/restart.txt"
rsync -a --chmod=D755,F644 --exclude='/.htaccess' --exclude='/api/' --exclude='/index.html' "$bundle/" "$WEB_ROOT/"
install -m 0644 "$bundle/index.html" "$WEB_ROOT/index.html.new"
mv "$WEB_ROOT/index.html.new" "$WEB_ROOT/index.html"
printf 'Published %s\n' "$revision"
