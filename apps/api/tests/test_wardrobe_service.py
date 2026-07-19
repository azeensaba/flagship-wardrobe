from decimal import Decimal
from app.wardrobe.schemas import ItemCreate
def test_item_schema_rejects_negative_price()->None:
    try:ItemCreate(name="Coat",category="outerwear",color="black",purchase_price=Decimal("-1"))
    except ValueError:return
    raise AssertionError("negative price should fail validation")
