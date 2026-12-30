#!/bin/sh
set -eu

cd "$(dirname "$0")/.."
schema="$(mktemp)"
trap 'rm -f "$schema"' EXIT
(cd ../api && PYTHONPATH=. uv run --locked python ../web/scripts/export-web-openapi.py) > "$schema"
openapi-typescript "$schema" --output lib/api/schema.d.ts
