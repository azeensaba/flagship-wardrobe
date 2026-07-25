from datetime import UTC,datetime,timedelta
from app.recommendations.rules import evaluate_underuse
NOW=datetime(2026,8,21,tzinfo=UTC)
def test_rule_thresholds()->None:
    assert evaluate_underuse(NOW-timedelta(days=10),NOW-timedelta(days=200),now=NOW).decision=="keep"
    assert evaluate_underuse(NOW-timedelta(days=70),NOW-timedelta(days=200),now=NOW).decision=="reinvent"
    assert evaluate_underuse(NOW-timedelta(days=120),NOW-timedelta(days=200),now=NOW).decision=="donate"
def test_exemptions_override_underuse()->None:
    assert evaluate_underuse(None,NOW-timedelta(days=365),sentimental=True,now=NOW).excluded
    assert evaluate_underuse(None,NOW-timedelta(days=365),seasonal_exempt=True,now=NOW).excluded
