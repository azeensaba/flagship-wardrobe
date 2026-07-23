from pathlib import Path
def test_wear_events_have_database_idempotency_constraint()->None:
 source=Path("app/wear_tracking/models.py").read_text();assert "uq_wear_events_user_id_idempotency_key" in source
def test_service_has_short_duplicate_guard()->None:
 source=Path("app/wear_tracking/service.py").read_text();assert "timedelta(minutes=2)" in source
