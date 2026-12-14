# -*- coding: utf-8 -*-
"""公司员工管理平台 · 后端入口（开发题 3）。

启动：
    uvicorn backend.main:app --reload --port 8001
页面：
    http://127.0.0.1:8001/        登录页
接口文档：
    http://127.0.0.1:8001/docs
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import FRONTEND_DIR
from .response import error, success
from .routers import auth, employees, meta, stats
from .seed import init_database

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("employee-platform")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动时建表 + 初始化默认管理员与演示数据。"""
    init_database()
    logger.info("服务已启动，登录页：http://127.0.0.1:8001/")
    yield


app = FastAPI(
    title="公司员工管理平台 API",
    version="1.0.0",
    description=(
        "开发题 3 · 模拟商单：公司员工管理平台。\n\n"
        "技术栈：FastAPI + SQLAlchemy 2.0 + SQLite + 原生 HTML/CSS/JavaScript。\n\n"
        "统一返回格式：`{\"code\": 0, \"msg\": \"ok\", \"data\": ...}`，出错时 `code` 非 0。\n\n"
        "除 `/api/auth/login` 外，其余接口都需要请求头 `Authorization: Bearer <token>`。"
    ),
    lifespan=lifespan,
)

# 前后端分离部署时允许跨域（示例放开全部来源，生产请收窄）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def no_cache_html(request: Request, call_next):
    """页面不缓存，避免改版后浏览器仍显示旧的登录页。"""
    response = await call_next(request)
    if "text/html" in response.headers.get("content-type", ""):
        response.headers["Cache-Control"] = "no-store, must-revalidate"
    return response


# --------------------------------------------------------------------------- #
# 全局异常处理：统一返回格式
# --------------------------------------------------------------------------- #
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=error(exc.status_code, str(exc.detail)),
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    details = [
        {
            "field": ".".join(str(part) for part in err.get("loc", ())),
            "message": err.get("msg", "参数不合法"),
        }
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=error(status.HTTP_422_UNPROCESSABLE_ENTITY, "参数校验失败", details),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("未捕获异常：%s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error(status.HTTP_500_INTERNAL_SERVER_ERROR, "服务器内部错误"),
    )


# --------------------------------------------------------------------------- #
# 业务路由
# --------------------------------------------------------------------------- #
app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(meta.router)
app.include_router(stats.router)


@app.get("/api/health", tags=["健康检查"], summary="健康检查")
def health() -> dict:
    """用于确认后端是否正常。"""
    return success({"status": "running"})


# --------------------------------------------------------------------------- #
# 前端静态页面（登录页 / 员工列表 / 部门统计）
# --------------------------------------------------------------------------- #
@app.get("/", include_in_schema=False)
def index_page() -> FileResponse:
    """根路径直接落到登录页。"""
    return FileResponse(FRONTEND_DIR / "login.html")


# 必须放在所有接口路由之后，避免把 /api/* 也当成静态文件匹配
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
