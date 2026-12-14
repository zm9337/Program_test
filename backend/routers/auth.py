# -*- coding: utf-8 -*-
"""登录 / 退出 / 当前用户。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..schemas import ApiResponse, LoginData, LoginRequest
from ..security import create_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["登录鉴权"])


@router.post("/login", response_model=ApiResponse[LoginData], summary="登录")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> ApiResponse[LoginData]:
    """账号密码登录，成功返回 Bearer Token。

    默认账号：admin / admin123
    """
    user = db.scalar(select(User).where(User.username == payload.username.strip()))
    # 用户名不存在与密码错误返回同一提示，避免账号枚举
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="账号或密码错误",
        )

    token, expires_at = create_token(user.username)
    return ApiResponse(
        msg="登录成功",
        data=LoginData(
            token=token,
            username=user.username,
            display_name=user.display_name,
            expires_at=expires_at,
        ),
    )


@router.post("/logout", response_model=ApiResponse[dict], summary="退出登录")
def logout(current_user: User = Depends(get_current_user)) -> ApiResponse[dict]:
    """无状态 token，服务端只需确认登录态有效，前端清除本地 token 即可。"""
    return ApiResponse(msg="已退出登录", data={"username": current_user.username})


@router.get("/me", response_model=ApiResponse[dict], summary="当前登录用户")
def me(current_user: User = Depends(get_current_user)) -> ApiResponse[dict]:
    """返回当前登录用户信息，供前端校验登录态。"""
    return ApiResponse(
        data={"username": current_user.username, "display_name": current_user.display_name}
    )
