from pydantic import BaseModel,str
class TokenClaims(BaseModel):
    sub:str
    email:str|None=None
