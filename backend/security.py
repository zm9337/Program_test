# -*- coding: utf-8 -*-
"""密码哈希与登录令牌（仅用标准库，无需额外依赖）。

密码：pbkdf2_hmac(sha256, 260000 次迭代) + 每用户随机盐，数据库中不出现明文。
令牌：HMAC-SHA256 签名的自包含 token（结构类似 JWT，但去掉依赖），
      内容为 {"sub": 用户名, "exp": 过期时间戳}。
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from datetime import datetime, timedelta, timezone

from .config import SECRET_KEY, TOKEN_TTL_HOURS

_ALGORITHM = "pbkdf2_sha256"
_ITERATIONS = 260_000


def hash_password(password: str) -> str:
    """生成 `pbkdf2_sha256$迭代次数$盐$摘要` 格式的哈希串。"""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ITERATIONS)
    return f"{_ALGORITHM}${_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """校验明文密码与数据库中的哈希是否匹配（常量时间比较）。"""
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$")
        if algorithm != _ALGORITHM:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(payload: str) -> str:
    return _b64encode(hmac.new(SECRET_KEY.encode("utf-8"), payload.encode("ascii"), hashlib.sha256).digest())


def create_token(username: str, ttl_hours: int = TOKEN_TTL_HOURS) -> tuple[str, datetime]:
    """签发登录令牌，返回 (token, 过期时间)。"""
    expires_at = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)
    payload = _b64encode(
        json.dumps({"sub": username, "exp": int(expires_at.timestamp())}).encode("utf-8")
    )
    return f"{payload}.{_sign(payload)}", expires_at


def decode_token(token: str) -> str | None:
    """校验令牌签名与有效期，合法则返回用户名，否则返回 None。"""
    try:
        payload, signature = token.split(".")
        if not hmac.compare_digest(signature, _sign(payload)):
            return None
        data = json.loads(_b64decode(payload))
        username = data.get("sub")
        expires = int(data.get("exp", 0))
    except (ValueError, TypeError, UnicodeDecodeError):
        return None
    if not username or expires < int(time.time()):
        return None
    return str(username)
