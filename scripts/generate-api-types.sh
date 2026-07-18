#!/usr/bin/env sh
set -eu
curl -fsS http://localhost:8000/openapi.json > openapi.json
cd apps/web && npm run types:generate
