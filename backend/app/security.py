"""
Access control for the deployed API, and a guard on user-supplied target URLs.
"""

import hmac
import ipaddress
import socket
from fastapi import Header, HTTPException
from app import config

from urllib.parse import urlsplit


def require_api_key(x_api_key: str | None = Header(default = None)) -> None:
    if not config.LOGIN_API_KEY:
        if config.DEPLOYED: # fail closed: a forgotten key must not leave API open
            raise HTTPException(503, "Server has no LOGIN_API_KEY configured")
        return # local development

    if not hmac.compare_digest((x_api_key or "").encode(), config.LOGIN_API_KEY.encode()):
        raise HTTPException(401, "Missing or invalid X-API-Key header")


def check_target_url(url: str) -> None:
    """Raise ValueError unless the URL is http(s) and, when private targets are
    disallowed, every address it resolves to is public. A hostname that changes
    its DNS answer between this check and the request can still get through.
    """
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("Target URL must be a full http:// or https:// URL")
    
    if config.ALLOW_PRIVATE_TARGETS:
        return
    try:
        infos = socket.getaddrinfo(parts.hostname, None)
    except (socket.gaierror, UnicodeError) as exc:
        raise ValueError(f"Could not resolve target host: {parts.hostname}") from exc
    
    for info in infos:
        if not ipaddress.ip_address(info[4][0].split("%")[0]).is_global:
            raise ValueError("Target URL points to a private or local address")