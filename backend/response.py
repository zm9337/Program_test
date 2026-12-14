# -*- coding: utf-8 -*-
"""统一响应构造工具。

约定：{"code": 0, "msg": "ok", "data": ...}；出错时 code 非 0。
"""

from __future__ import annotations

from typing import Any


def success(data: Any = None, msg: str = "ok") -> dict[str, Any]:
    """成功响应。"""
    return {"code": 0, "msg": msg, "data": data}


def error(code: int, msg: str, data: Any = None) -> dict[str, Any]:
    """失败响应，code 与 HTTP 语义保持一致（400 / 401 / 404 / 422 / 500 …）。"""
    return {"code": code, "msg": msg, "data": data}
