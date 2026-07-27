from typing import Literal
from pydantic import BaseModel,Field,model_validator
Difficulty=Literal["no_sewing","beginner_diy","major_alteration"]
class ReinventionIdea(BaseModel):difficulty:Difficulty;title:str=Field(min_length=3,max_length=120);instructions:list[str]=Field(min_length=1,max_length=8);materials:list[str]=Field(default_factory=list,max_length=12);why_it_works:str=Field(min_length=10,max_length=500)
class ReinventionOutput(BaseModel):
    garment_summary:str=Field(min_length=10,max_length=500);recommendations:list[ReinventionIdea]=Field(min_length=3,max_length=3)
    @model_validator(mode="after")
    def all_difficulties(self):
        expected={"no_sewing","beginner_diy","major_alteration"};actual={r.difficulty for r in self.recommendations}
        if actual!=expected:raise ValueError("recommendations must include exactly one idea at each difficulty")
        return self
