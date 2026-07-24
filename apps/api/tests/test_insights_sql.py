from pathlib import Path
def test_insights_use_postgres_aggregations()->None:
 source=Path("app/insights/queries.py").read_text().lower();assert "count(" in source and "group by" in source and "lag(" in source
def test_insights_do_not_use_pandas_for_request_queries()->None:assert "pandas" not in Path("app/insights/queries.py").read_text().lower()
