import logging
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings

jwks_client = jwt.PyJWKClient(f"{settings.supabase_url}/auth/v1/.well-known/jwks.json")
bearer = HTTPBearer()
logger = logging.getLogger("uvicorn.error")

def current_user_id(cred: HTTPAuthorizationCredentials = Depends(bearer)) -> str:
    try:
        signing_key = jwks_client.get_signing_key_from_jwt(cred.credentials).key
        payload = jwt.decode(
            cred.credentials,
            signing_key,
            algorithms=["ES256","RS256"],
            audience="authenticated",
        )
        return payload["sub"]
    except Exception as e:
        logger.warning("Failed to validate JWT token: %s: %s", type(e).__name__, str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )