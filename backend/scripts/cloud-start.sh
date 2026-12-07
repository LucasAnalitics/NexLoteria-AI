#!/usr/bin/env bash
set -euo pipefail
alembic upgrade head
python -m app.initial_data
exec fastapi run --host 0.0.0.0 --port "${PORT:-8000}" --workers 1
