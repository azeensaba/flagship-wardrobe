import jwt
from fastapi import HTTPException,status
from app.core.config import get_settings
settings=get_settings()
_jwks=jwt.PyJWKClient(settings.oidc_jwks_url)
def decode_access_token(token:str)->dict[str,object]:
    try:
        key=_jwks.get_signing_key_from_jwt(token).key
        return jwt.decode(token,key,algorithms=["RS256"],audience=settings.oidc_audience,issuer=settings.oidc_issuer)
    except Exception as exc: raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="invalid access token") from exc
