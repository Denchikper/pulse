#!/bin/sh
set -eu

cd "$(dirname "$0")/.."

for path in LICENSE README.md AGENTS.md ROADMAP.md docs/README.md docs/README.en.md .env.example; do
    if [ ! -s "$path" ]; then
        printf 'Missing or empty file: %s\n' "$path" >&2
        exit 1
    fi
done

for path in apps/web apps/api firmware hardware contracts deploy tests; do
    if [ ! -d "$path" ]; then
        printf 'Missing directory: %s\n' "$path" >&2
        exit 1
    fi
done

for path in .env .env.production private.key secrets/token.txt organization.yaml; do
    if ! git check-ignore -q -- "$path"; then
        printf 'Local secret or inventory is not ignored: %s\n' "$path" >&2
        exit 1
    fi
done

if git check-ignore -q -- .env.example; then
    printf 'The environment example must be trackable.\n' >&2
    exit 1
fi

printf '%s foundation checks passed.\n' 'Pulse'
