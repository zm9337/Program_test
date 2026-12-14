# -*- coding: utf-8 -*-
"""公共依赖：Bearer Token 鉴权。"""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .models import User
from .security import decode_token

bearer_scheme = HTTPBearer(
    auto_error=False,
    description="登录接口返回的 token，请求头格式：Authorization: Bearer <token>",
)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """校验请求头中的 token，返回当前登录用户；未登录/失效统一抛 401。"""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="未登录或登录已失效，请重新登录",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None or not credentials.credentials:
        raise unauthorized

    username = decode_token(credentials.credentials)
    if username is None:
        raise unauthorized

    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        raise unauthorized
    return user
