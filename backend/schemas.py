# -*- coding: utf-8 -*-
"""Pydantic v2 模型与统一响应结构。"""

from __future__ import annotations

from datetime import date, datetime
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

T = TypeVar("T")
StatusLiteral = Literal["在职", "离职"]


class ApiResponse(BaseModel, Generic[T]):
    """统一返回格式 {"code": 0, "msg": "ok", "data": ...}。"""

    code: int = 0
    msg: str = "ok"
    data: T | None = None


class PageResult(BaseModel, Generic[T]):
    """分页结构。"""

    total: int
    page: int
    page_size: int
    pages: int
    items: list[T]


# --------------------------------------------------------------------------- #
# 登录
# --------------------------------------------------------------------------- #
class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=64)


class LoginData(BaseModel):
    token: str
    username: str
    display_name: str
    expires_at: datetime


# --------------------------------------------------------------------------- #
# 员工
# --------------------------------------------------------------------------- #
def _strip_text(value: str) -> str:
    text = value.strip()
    if not text:
        raise ValueError("不能为空，也不能只包含空格")
    return text


def _check_hire_date(value: date) -> date:
    today = date.today()
    if value > today:
        raise ValueError("入职日期不能晚于今天")
    if value < date(1990, 1, 1):
        raise ValueError("入职日期不合法，不能早于 1990-01-01")
    return value


class EmployeeBase(BaseModel):
    """新增员工入参（同时作为出参基类）。"""

    emp_no: str = Field(
        min_length=2, max_length=20, pattern=r"^[A-Za-z0-9_-]+$", description="工号，字母/数字/_/-"
    )
    name: str = Field(min_length=1, max_length=20, description="姓名，必填")
    department: str = Field(min_length=1, max_length=50, description="部门")
    position: str = Field(min_length=1, max_length=50, description="职位")
    phone: str = Field(pattern=r"^1\d{10}$", description="手机号，11 位且以 1 开头")
    hire_date: date = Field(description="入职日期，不能晚于今天")
    status: StatusLiteral = Field(default="在职", description="状态：在职 / 离职")

    @field_validator("name", "department", "position")
    @classmethod
    def validate_text(cls, value: str) -> str:
        return _strip_text(value)

    @field_validator("emp_no")
    @classmethod
    def validate_emp_no(cls, value: str) -> str:
        return value.strip()

    @field_validator("hire_date")
    @classmethod
    def validate_hire_date(cls, value: date) -> date:
        return _check_hire_date(value)


class EmployeeCreate(EmployeeBase):
    """新增员工。"""


class EmployeeUpdate(BaseModel):
    """更新员工：只传需要修改的字段。"""

    emp_no: str | None = Field(default=None, min_length=2, max_length=20, pattern=r"^[A-Za-z0-9_-]+$")
    name: str | None = Field(default=None, min_length=1, max_length=20)
    department: str | None = Field(default=None, min_length=1, max_length=50)
    position: str | None = Field(default=None, min_length=1, max_length=50)
    phone: str | None = Field(default=None, pattern=r"^1\d{10}$")
    hire_date: date | None = None
    status: StatusLiteral | None = None

    @field_validator("name", "department", "position")
    @classmethod
    def validate_text(cls, value: str | None) -> str | None:
        return None if value is None else _strip_text(value)

    @field_validator("hire_date")
    @classmethod
    def validate_hire_date(cls, value: date | None) -> date | None:
        return None if value is None else _check_hire_date(value)


class EmployeeOut(EmployeeBase):
    """员工出参。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


# --------------------------------------------------------------------------- #
# 统计
# --------------------------------------------------------------------------- #
class DepartmentStat(BaseModel):
    """单个部门的统计结果。"""

    department: str
    headcount: int = Field(description="部门总人数")
    active_count: int = Field(description="在职人数")
    avg_years: float = Field(description="平均入职时长（年，保留 1 位小数）")


class StatsSummary(BaseModel):
    """统计页整体数据。"""

    total_employees: int
    active_employees: int
    department_count: int
    departments: list[DepartmentStat]
