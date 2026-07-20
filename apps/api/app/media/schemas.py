from uuid import UUID
from pydantic import BaseModel,Field
class UploadRequest(BaseModel):
    item_id:UUID;content_type:str;size_bytes:int=Field(gt=0)
class UploadTicket(BaseModel):
    media_id:UUID;url:str;fields:dict[str,str]
