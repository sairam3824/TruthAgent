#!/usr/bin/env sh
set -eu

PORT_VALUE="${PORT:-8000}"
HOST_VALUE="${HOST:-0.0.0.0}"

exec uvicorn src.main:app --host "${HOST_VALUE}" --port "${PORT_VALUE}"
