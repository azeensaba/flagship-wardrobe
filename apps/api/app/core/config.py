from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings,SettingsConfigDict
class Settings(BaseSettings):
    model_config=SettingsConfigDict(env_file=".env",extra="ignore")
    environment:str="development"
    database_url:str="postgresql+psycopg://wardrobe:wardrobe@localhost:5432/wardrobe"
    oidc_issuer:str="https://example.invalid/"
    oidc_audience:str="wardrobe-api"
    oidc_jwks_url:str="https://example.invalid/.well-known/jwks.json"
    auth_mode:str="development"
    cors_origins:list[str]=Field(default_factory=lambda:["http://localhost:5173"])
    s3_endpoint_url:str|None="http://localhost:9000"
    s3_public_endpoint_url:str|None="http://localhost:9000"
    s3_bucket:str="wardrobe"
    s3_region:str="us-east-1"
    aws_access_key_id:str|None="minioadmin"
    aws_secret_access_key:str|None="minioadmin"
    redis_url:str="redis://localhost:6379/0"
    ai_api_url:str="https://api.openai.com/v1/chat/completions"
    ai_api_key:str|None=None
    ai_model:str="gpt-5-mini"
    max_upload_bytes:int=8_000_000
@lru_cache
def get_settings()->Settings:return Settings()
