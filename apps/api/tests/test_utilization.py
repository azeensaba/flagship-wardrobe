def utilization(worn:int,total:int)->float:return round(worn/total*100,1) if total else 0.0
def test_utilization()->None:assert utilization(18,30)==60.0
def test_empty_wardrobe()->None:assert utilization(0,0)==0.0
