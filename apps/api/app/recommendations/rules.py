from dataclasses import dataclass
from datetime import UTC,datetime
@dataclass(frozen=True)
class RuleResult:decision:str;reason:str;days_since_worn:int|None;excluded:bool=False
def evaluate_underuse(last_worn_at:datetime|None,created_at:datetime,sentimental:bool=False,seasonal_exempt:bool=False,now:datetime|None=None)->RuleResult:
    if sentimental:return RuleResult("keep","Sentimental items are excluded from underuse review.",None,True)
    if seasonal_exempt:return RuleResult("keep","Seasonal items can be excluded while out of season.",None,True)
    now=now or datetime.now(UTC);anchor=last_worn_at or created_at;days=max(0,(now-anchor).days)
    if days<30:return RuleResult("keep",f"Worn or added within the last {days} days.",days)
    if days<60:return RuleResult("keep",f"Only {days} days since the last wear; keep observing.",days)
    if days<90:return RuleResult("reinvent",f"Underused for {days} days; try a low-cost reinvention before replacing it.",days)
    return RuleResult("donate",f"No wear for {days} days; review for donation or reinvention.",days)
