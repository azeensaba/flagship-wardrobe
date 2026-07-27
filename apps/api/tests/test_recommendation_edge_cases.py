from datetime import UTC,datetime,timedelta
from app.recommendations.rules import evaluate_underuse
NOW=datetime(2026,8,21,tzinfo=UTC)
def test_new_unworn_item_uses_created_date()->None:assert evaluate_underuse(None,NOW-timedelta(days=12),now=NOW).decision=="keep"
def test_exact_90_days_is_reviewed_for_donation()->None:assert evaluate_underuse(NOW-timedelta(days=90),NOW-timedelta(days=400),now=NOW).decision=="donate"
