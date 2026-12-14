# -*- coding: utf-8 -*-
"""元数据接口：部门下拉框数据源。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Employee
from ..schemas import ApiResponse

router = APIRouter(
    prefix="/api/departments",
    tags=["元数据"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=ApiResponse[list[str]], summary="部门列表")
def list_departments(db: Session = Depends(get_db)) -> ApiResponse[list[str]]:
    """返回员工表中出现过的部门，供前端筛选下拉框使用。"""
    departments = db.scalars(
        select(Employee.department).distinct().order_by(Employee.department)
    ).all()
    return ApiResponse(data=list(departments))
