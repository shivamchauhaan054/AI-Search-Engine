import jwt
from jwt import PyJWKClient
from ai_orchestrator_core.config.settings import get_settings
from ai_orchestrator_core.utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()

CLERK_DOMAIN = settings.clerk_domain or "clerk.gusto-dash.com" # Fallback or empty
JWKS_URL = f"https://{CLERK_DOMAIN}/.well-known/jwks.json"

def verify_clerk_token(token: str):
    try:
        jwks_client = PyJWKClient(JWKS_URL)
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        data = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            options={"verify_aud": False}, # specific audience verification can be added if needed
            leeway=10
        )
        return data
    except Exception as e:
        logger.error(f"Token verification failed: {e}")
        return None

