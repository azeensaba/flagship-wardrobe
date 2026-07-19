from pathlib import Path
def test_repository_scopes_item_lookup_to_user()->None:
    source=Path("app/wardrobe/repository.py").read_text()
    assert "ClothingItem.user_id==user_id" in source
