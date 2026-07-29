def success_rate(pairs:list[tuple[int,int]])->float|None:
 eligible=[p for p in pairs if p!=(0,0)];return round(sum(1 for before,after in eligible if after>before)/len(eligible)*100,1) if eligible else None
def test_ai_intervention_success_rate()->None:assert success_rate([(1,7),(4,2),(2,3)])==66.7
def test_no_observed_wears_has_no_rate()->None:assert success_rate([(0,0)]) is None
