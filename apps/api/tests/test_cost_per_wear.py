from decimal import Decimal
def cost_per_wear(price:Decimal|None,count:int)->Decimal|None:return (price/Decimal(count)).quantize(Decimal("0.01")) if price is not None and count else None
def test_cost_per_wear()->None:assert cost_per_wear(Decimal("120"),8)==Decimal("15.00")
def test_unworn_has_no_cost_per_wear()->None:assert cost_per_wear(Decimal("120"),0) is None
