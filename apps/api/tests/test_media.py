from app.media.router import ALLOWED
from app.core.config import Settings
def test_media_types_are_explicit()->None:assert set(ALLOWED)=={"image/jpeg","image/png","image/webp"}
def test_upload_limit_is_bounded()->None:assert Settings().max_upload_bytes<=10_000_000
