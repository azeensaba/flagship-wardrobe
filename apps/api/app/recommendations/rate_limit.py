from fastapi import HTTPException
from redis.asyncio import Redis
from app.core.config import get_settings
async def enforce_ai_rate_limit(user_id:str,limit:int=8,window_seconds:int=3600)->None:
    redis=Redis.from_url(get_settings().redis_url,decode_responses=True);key=f"rate:reinvent:{user_id}"
    try:
        count=await redis.incr(key)
        if count==1:await redis.expire(key,window_seconds)
        if count>limit:raise HTTPException(429,"AI reinvention rate limit exceeded")
    finally:await redis.aclose()
