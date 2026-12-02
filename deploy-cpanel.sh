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
"$APP_PYTHON" - "$bundle" "$WEB_ROOT" << 'PY'
import os, shutil, sys
src, dst = sys.argv[1], sys.argv[2]
for root, dirs, files in os.walk(src):
    rel = os.path.relpath(root, src)
    if rel == ".":
        dirs[:] = [d for d in dirs if d != "api"]
        files = [f for f in files if f not in (".htaccess", "index.html")]
    target_dir = dst if rel == "." else os.path.join(dst, rel)
    os.makedirs(target_dir, mode=0o755, exist_ok=True)
    os.chmod(target_dir, 0o755)
    for f in files:
        s_file = os.path.join(root, f)
        d_file = os.path.join(target_dir, f)
        shutil.copy2(s_file, d_file)
        os.chmod(d_file, 0o644)
PY
install -m 0644 "$bundle/index.html" "$WEB_ROOT/index.html.new"
mv "$WEB_ROOT/index.html.new" "$WEB_ROOT/index.html"
printf 'Published %s\n' "$revision"