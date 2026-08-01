#!/usr/bin/env sh
set -eu
(cd apps/api && python ../../scripts/export_openapi.py)
cd apps/web
npx openapi-typescript ../../apps/api/openapi.json -o src/api/schema.d.ts
