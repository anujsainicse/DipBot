"""Security utilities for authentication, authorization, and encryption."""
import hashlib
import hmac
import ipaddress
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Any, Callable, Dict, List, Optional, Set, Union

from cryptography.fernet import Fernet
from jose import JWTError, jwt
from loguru import logger
from passlib.context import CryptContext

from app.core.config import settings
from app.core.redis import redis_manager


# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class RateLimiter:
    """Rate limiting per user/IP."""

    def __init__(
        self,
        max_requests: int = 100,
        window_seconds: int = 60,
        redis_manager: Optional[Any] = None
    ):
        """Initialize rate limiter."""
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.redis = redis_manager or redis_manager

    async def check_rate_limit(self, identifier: str) -> tuple[bool, int]:
        """Check if identifier has exceeded rate limit."""
        key = f"rate_limit:{identifier}"

        # Get current count
        count = await self.redis.get(key)
        if count is None:
            count = 0
        else:
            count = int(count)

        if count >= self.max_requests:
            ttl = await self.redis.ttl(key)
            return False, ttl

        # Increment counter
        new_count = await self.redis.client.incr(key)
        if new_count == 1:
            await self.redis.expire(key, self.window_seconds)

        return True, self.max_requests - new_count

    def limit(self, get_identifier: Optional[Callable] = None):
        """Decorator for rate limiting endpoints."""
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                # Get identifier
                if get_identifier:
                    identifier = get_identifier(*args, **kwargs)
                else:
                    # Try to extract from kwargs (assuming request object)
                    request = kwargs.get("request")
                    if request:
                        identifier = request.client.host
                    else:
                        identifier = "unknown"

                # Check rate limit
                allowed, remaining = await self.check_rate_limit(identifier)
                if not allowed:
                    raise Exception(
                        f"Rate limit exceeded. Try again in {remaining} "
                        "seconds"
                    )

                return await func(*args, **kwargs)

            return wrapper
        return decorator


class IPWhitelist:
    """IP whitelist validation."""

    def __init__(self, whitelist: Optional[List[str]] = None):
        """Initialize IP whitelist."""
        self.whitelist: Set[ipaddress.IPv4Network] = set()
        if whitelist:
            for ip in whitelist:
                try:
                    # Support both single IPs and CIDR notation
                    self.whitelist.add(ipaddress.ip_network(ip))
                except ValueError as e:
                    logger.error(f"Invalid IP in whitelist: {ip} - {e}")

    def is_allowed(self, ip: str) -> bool:
        """Check if IP is in whitelist."""
        if not self.whitelist:
            # No whitelist means all IPs are allowed
            return True

        try:
            ip_addr = ipaddress.ip_address(ip)
            for network in self.whitelist:
                if ip_addr in network:
                    return True
            return False
        except ValueError:
            logger.error(f"Invalid IP address: {ip}")
            return False

    def add_ip(self, ip: str):
        """Add IP to whitelist."""
        try:
            self.whitelist.add(ipaddress.ip_network(ip))
            logger.info(f"Added {ip} to whitelist")
        except ValueError as e:
            logger.error(f"Failed to add IP to whitelist: {ip} - {e}")

    def remove_ip(self, ip: str):
        """Remove IP from whitelist."""
        try:
            network = ipaddress.ip_network(ip)
            self.whitelist.discard(network)
            logger.info(f"Removed {ip} from whitelist")
        except ValueError as e:
            logger.error(f"Failed to remove IP from whitelist: {ip} - {e}")


class EncryptionManager:
    """Encryption manager using Fernet."""

    def __init__(self, key: Optional[str] = None):
        """Initialize encryption manager."""
        if key:
            self.fernet = Fernet(key.encode())
        else:
            # Generate or get key from settings
            encryption_key = settings.ENCRYPTION_KEY
            if not encryption_key:
                encryption_key = Fernet.generate_key().decode()
                logger.warning(
                    "Generated new encryption key - save this in settings!"
                )
            self.fernet = Fernet(encryption_key.encode())

    def encrypt(self, data: str) -> str:
        """Encrypt string data."""
        if not data:
            return ""
        encrypted = self.fernet.encrypt(data.encode())
        return encrypted.decode()

    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt encrypted string."""
        if not encrypted_data:
            return ""
        try:
            decrypted = self.fernet.decrypt(encrypted_data.encode())
            return decrypted.decode()
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            return ""

    def encrypt_dict(self, data: Dict[str, Any]) -> str:
        """Encrypt dictionary data."""
        import json
        json_str = json.dumps(data)
        return self.encrypt(json_str)

    def decrypt_dict(self, encrypted_data: str) -> Dict[str, Any]:
        """Decrypt to dictionary."""
        import json
        decrypted = self.decrypt(encrypted_data)
        if decrypted:
            try:
                return json.loads(decrypted)
            except json.JSONDecodeError:
                logger.error("Failed to decode decrypted JSON")
        return {}


# JWT Token Management
def create_access_token(
    subject: Union[str, Any],
    expires_delta: Optional[timedelta] = None,
    additional_claims: Optional[Dict[str, Any]] = None
) -> str:
    """Create a JWT access token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = (
            datetime.now(timezone.utc) +
            timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )

    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "access",
        "iat": datetime.now(timezone.utc),
        "jti": secrets.token_urlsafe(16)  # JWT ID for revocation
    }

    if additional_claims:
        to_encode.update(additional_claims)

    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def create_refresh_token(
    subject: Union[str, Any],
    expires_delta: Optional[timedelta] = None,
    additional_claims: Optional[Dict[str, Any]] = None
) -> str:
    """Create a JWT refresh token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = (
            datetime.now(timezone.utc) +
            timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        )

    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "refresh",
        "iat": datetime.now(timezone.utc),
        "jti": secrets.token_urlsafe(16)
    }

    if additional_claims:
        to_encode.update(additional_claims)

    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def decode_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise Exception("Token has expired")
    except jwt.JWTClaimsError:
        raise Exception("Invalid token claims")
    except JWTError:
        raise Exception("Invalid token")


def verify_token(token: str, token_type: str = "access") -> str:
    """Verify a token and return the subject."""
    payload = decode_token(token)

    if payload.get("type") != token_type:
        raise Exception(f"Invalid token type. Expected {token_type}")

    subject = payload.get("sub")
    if subject is None:
        raise Exception("Token missing subject")

    return subject


async def revoke_token(token: str) -> bool:
    """Revoke a token by adding it to blacklist."""
    try:
        payload = decode_token(token)
        jti = payload.get("jti")
        if not jti:
            return False

        # Add to Redis blacklist with expiration
        exp = payload.get("exp")
        ttl = (
            exp - datetime.now(timezone.utc).timestamp() if exp else 3600
        )

        key = f"revoked_token:{jti}"
        await redis_manager.set(key, "1", expire=int(ttl))

        logger.info(f"Token revoked: {jti}")
        return True
    except Exception as e:
        logger.error(f"Failed to revoke token: {e}")
        return False


async def is_token_revoked(token: str) -> bool:
    """Check if token is revoked."""
    try:
        payload = decode_token(token)
        jti = payload.get("jti")
        if not jti:
            return False

        key = f"revoked_token:{jti}"
        return await redis_manager.exists(key)
    except Exception:
        return True  # Treat invalid tokens as revoked


# Password Management
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against a hashed password."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)


def validate_password_strength(password: str) -> tuple[bool, str]:
    """Validate password strength."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"

    if not any(c.isupper() for c in password):
        return (
            False, "Password must contain at least one uppercase letter"
        )

    if not any(c.islower() for c in password):
        return (
            False, "Password must contain at least one lowercase letter"
        )

    if not any(c.isdigit() for c in password):
        return False, "Password must contain at least one digit"

    special_chars = "!@#$%^&*()_+-=[]{}|;:,.<>?"
    if not any(c in special_chars for c in password):
        return (
            False, "Password must contain at least one special character"
        )

    return True, "Password is strong"


# API Key Management
def create_api_key() -> tuple[str, str]:
    """Create a secure API key and secret."""
    api_key = f"pk_{secrets.token_urlsafe(32)}"
    api_secret = f"sk_{secrets.token_urlsafe(48)}"
    return api_key, api_secret


def hash_api_key(api_key: str) -> str:
    """Hash an API key for storage."""
    # Use SHA256 for API keys (faster than bcrypt for this use case)
    return hashlib.sha256(api_key.encode()).hexdigest()


def verify_api_key(plain_api_key: str, hashed_api_key: str) -> bool:
    """Verify an API key against its hash."""
    return hash_api_key(plain_api_key) == hashed_api_key


def generate_api_signature(
    api_secret: str,
    method: str,
    path: str,
    params: Optional[Dict[str, Any]] = None,
    timestamp: Optional[int] = None
) -> str:
    """Generate API request signature."""
    if timestamp is None:
        timestamp = int(
            datetime.now(timezone.utc).timestamp() * 1000
        )

    # Create signature payload
    payload = f"{timestamp}{method.upper()}{path}"
    if params:
        import json
        payload += json.dumps(
            params, separators=(",", ":"), sort_keys=True
        )

    # Generate HMAC signature
    signature = hmac.new(
        api_secret.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()

    return signature


def verify_api_signature(
    api_secret: str,
    signature: str,
    method: str,
    path: str,
    params: Optional[Dict[str, Any]] = None,
    timestamp: int = None,
    max_age_seconds: int = 60
) -> bool:
    """Verify API request signature."""
    if timestamp:
        # Check if request is too old
        now = int(
            datetime.now(timezone.utc).timestamp() * 1000
        )
        if abs(now - timestamp) > max_age_seconds * 1000:
            logger.warning("API signature expired")
            return False

    # Generate expected signature
    expected = generate_api_signature(
        api_secret, method, path, params, timestamp
    )

    # Constant-time comparison to prevent timing attacks
    return hmac.compare_digest(signature, expected)


# Email tokens
def create_email_token(
    email: str, token_type: str, expire_hours: int = 24
) -> str:
    """Create an email-related token."""
    expire = datetime.now(timezone.utc) + timedelta(hours=expire_hours)
    to_encode = {
        "exp": expire,
        "sub": email,
        "type": token_type,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )


def verify_email_token(token: str, expected_type: str) -> Optional[str]:
    """Verify an email token and return the email."""
    try:
        payload = decode_token(token)
        if payload.get("type") != expected_type:
            return None
        return payload.get("sub")
    except Exception:
        return None


# Convenience functions
def create_password_reset_token(email: str) -> str:
    """Create a password reset token."""
    return create_email_token(email, "password_reset", expire_hours=1)


def verify_password_reset_token(token: str) -> Optional[str]:
    """Verify a password reset token."""
    return verify_email_token(token, "password_reset")


def create_email_verification_token(email: str) -> str:
    """Create an email verification token."""
    return create_email_token(
        email, "email_verification", expire_hours=24*7
    )


def verify_email_verification_token(token: str) -> Optional[str]:
    """Verify an email verification token."""
    return verify_email_token(token, "email_verification")


# Global instances
rate_limiter = RateLimiter()
ip_whitelist = IPWhitelist(
    settings.IP_WHITELIST if hasattr(settings, 'IP_WHITELIST') else None
)
encryption_manager = EncryptionManager()
