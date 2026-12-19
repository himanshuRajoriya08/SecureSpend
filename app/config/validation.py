import logging
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def validate_config(app):
    required_config = app.config.get("REQUIRED_CONFIGS", [])
    for key in required_config:
        if not app.config.get(key):
            logger.error("Missing required configuration: %s", key)
            raise RuntimeError(f"Missing required configuration: {key}")

    if app.config.get("REQUIRED_CONFIGS") and app.config.get("APP_ENV") == "production":
        storage_url = app.config.get("RATELIMIT_STORAGE_URL", "")
        if storage_url.startswith("memory://"):
            raise RuntimeError("Production must use a shared rate-limit storage backend.")
        if not storage_url.startswith(("redis://", "rediss://")):
            raise RuntimeError("Production rate-limit storage must use Redis.")
        frontend_url = urlparse(app.config["FRONTEND_URL"])
        if frontend_url.scheme != "https" or not frontend_url.netloc:
            raise RuntimeError("Production FRONTEND_URL must be an absolute HTTPS URL.")
