import os
import psycopg
import pytest
@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"),reason="integration database not configured")
def test_complete_migration_chain_created_core_tables()->None:
    with psycopg.connect(os.environ["TEST_DATABASE_URL"]) as conn:
        names={row[0] for row in conn.execute("select tablename from pg_tables where schemaname='public'")}
    assert {"users","clothing_items","wear_events","media_assets","recommendations","background_jobs","remodel_events"}<=names
