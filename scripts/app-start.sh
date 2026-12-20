#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ ! -x .venv/bin/uvicorn ]]; then
  echo "Missing .venv or uvicorn. Run: python -m venv .venv && .venv/bin/pip install -e ." >&2
  exit 1
fi

exec .venv/bin/uvicorn seo_agent.main:app --reload "$@"