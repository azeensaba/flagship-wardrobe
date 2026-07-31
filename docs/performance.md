# Performance engineering

Targets: `GET /api/items` p95 under 300 ms, `POST /api/wear-events/items/:id` p95 under 300 ms, and `GET /api/insights` p95 under 500 ms at portfolio-scale load.

The first obvious hot path was the closet list: it originally performed one item query and then two queries per garment for media and wear aggregates. It now uses wear and media CTEs to keep the path set-oriented and to avoid row multiplication when an item has both multiple wear events and multiple images; the supporting indexes in migration `010` cover active-item filtering, media lookup, and remodel outcome windows. The insight queries already execute aggregation in PostgreSQL using `COUNT`, `GROUP BY`, `MAX`, and `LAG` rather than loading events into Python.

Seed a non-production database with `python scripts/seed_load_test.py`, capture `EXPLAIN (ANALYZE, BUFFERS)` for the insights SQL, then run `python scripts/load_test.py --base-url https://staging-api.example.com`. Record the before/after plans and p95 numbers here after each staging run; do not invent benchmark numbers when the target environment has not been measured.
