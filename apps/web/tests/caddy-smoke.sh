#!/bin/sh
set -eu

cd "$(dirname "$0")/../../.."
export PULSE_DB_PASSWORD=pulse-smoke-db
export PULSE_SITE_ADDRESS=http://localhost
export PULSE_BIND_IP=127.0.0.1
export PULSE_HTTP_PORT="${PULSE_SMOKE_HTTP_PORT:-18080}"
export PULSE_HTTPS_PORT="${PULSE_SMOKE_HTTPS_PORT:-18443}"

scratch=$(mktemp -d)
compose() {
  docker compose -p "pulse-web-smoke-$$" "$@"
}
cleanup() {
  rm -rf "$scratch"
  compose down --volumes >/dev/null
}
trap cleanup EXIT

compose up --build --detach --wait --wait-timeout 90
compose exec -T api python - <<'PY'
from sqlalchemy.orm import Session

from pulse_api.auth.service import bootstrap_admin
from pulse_api.database import create_database_engine
from pulse_api.settings import Settings

with Session(create_database_engine(Settings())) as db:
    bootstrap_admin(db, "smoke-operator", "pulse-smoke-password")
PY

base="http://localhost:$PULSE_HTTP_PORT"
curl --fail --silent --show-error --retry 5 --retry-connrefused "$base/en/controllers"   -o "$scratch/index.html"
grep -q 'id="root"' "$scratch/index.html"

api() {
  curl --silent --show-error -H 'X-Pulse-Console: 1' "$@"
}
registry="$base/api/admin/v1/devices"

test "$(api -o /dev/null -w '%{http_code}' "$registry")" = 401
test "$(api -c "$scratch/session" -D "$scratch/headers" -o /dev/null -w '%{http_code}'   -H 'Content-Type: application/json'   -d '{"username":"smoke-operator","password":"pulse-smoke-password"}'   "$base/api/admin/v1/auth/browser/login")" = 204
grep -iq '^set-cookie: pulse_admin_session=.*httponly' "$scratch/headers"

test "$(api -b "$scratch/session" -D "$scratch/headers" -o /dev/null -w '%{http_code}'   "$registry")" = 200
grep -iq '^cache-control: no-store' "$scratch/headers"
test "$(api -b "$scratch/session" -X POST -o /dev/null -w '%{http_code}'   "$base/api/admin/v1/auth/browser/logout")" = 204
test "$(api -b "$scratch/session" -o /dev/null -w '%{http_code}' "$registry")" = 401
printf '%s\n' 'Caddy browser session smoke test passed.'
