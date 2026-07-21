from datetime import date,datetime
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel,ConfigDict,Field
class ItemCreate(BaseModel):
    name:str=Field(min_length=1,max_length=120);category:str=Field(min_length=1,max_length=50);color:str=Field(min_length=1,max_length=50);purchase_price:Decimal|None=Field(default=None,ge=0);purchase_date:date|None=None;seasonality:str="all_season";notes:str|None=Field(default=None,max_length=2000)
class ItemUpdate(BaseModel):
    name:str|None=Field(default=None,min_length=1,max_length=120);category:str|None=None;color:str|None=None;purchase_price:Decimal|None=Field(default=None,ge=0);purchase_date:date|None=None;seasonality:str|None=None;notes:str|None=None
class ItemOut(BaseModel):
    model_config=ConfigDict(from_attributes=True);id:UUID;name:str;category:str;color:str;purchase_price:Decimal|None;purchase_date:date|None;seasonality:str;notes:str|None;created_at:datetime
class ItemView(ItemOut):
    image_url:str|None=None;wear_count:int=0;last_worn_at:datetime|None=None;cost_per_wear:Decimal|None=None
