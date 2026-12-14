# -*- coding: utf-8 -*-
"""后端配置。"""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = BASE_DIR / "backend"
FRONTEND_DIR = BASE_DIR / "frontend"
DB_FILE = BACKEND_DIR / "employee.db"
DATABASE_URL = f"sqlite:///{DB_FILE}"

# 生产环境请通过环境变量注入，切勿使用默认值
SECRET_KEY = os.getenv("APP_SECRET_KEY", "dev-only-secret-key-change-me-in-production")
TOKEN_TTL_HOURS = int(os.getenv("APP_TOKEN_TTL_HOURS", "8"))

# 默认超级管理员（首次启动自动创建）
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin123"

# 业务枚举
EMPLOYEE_STATUS = ("在职", "离职")
