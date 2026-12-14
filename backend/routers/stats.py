# -*- coding: utf-8 -*-
"""部门统计接口。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Employee
from ..schemas import ApiResponse, DepartmentStat, StatsSummary

router = APIRouter(
    prefix="/api/stats",
    tags=["统计"],
    dependencies=[Depends(get_current_user)],
)


@router.get(
    "/departments",
    response_model=ApiResponse[StatsSummary],
    summary="部门人数与平均入职时长",
)
def department_stats(db: Session = Depends(get_db)) -> ApiResponse[StatsSummary]:
    """按部门聚合：总人数、在职人数、平均入职时长（年）。

    入职时长在 SQL 中直接算：(今天 - 入职日期) / 365.25，保留 1 位小数。
    """
    tenure_days = func.julianday(func.date("now")) - func.julianday(Employee.hire_date)

    rows = db.execute(
        select(
            Employee.department,
            func.count(Employee.id).label("headcount"),
            func.sum(case((Employee.status == "在职", 1), else_=0)).label("active_count"),
            (func.avg(tenure_days) / 365.25).label("avg_years"),
        )
        .group_by(Employee.department)
        .order_by(func.count(Employee.id).desc(), Employee.department)
    ).all()

    departments = [
        DepartmentStat(
            department=row.department,
            headcount=int(row.headcount or 0),
            active_count=int(row.active_count or 0),
            avg_years=round(float(row.avg_years or 0), 1),
        )
        for row in rows
    ]

    summary = StatsSummary(
        total_employees=sum(item.headcount for item in departments),
        active_employees=sum(item.active_count for item in departments),
        department_count=len(departments),
        departments=departments,
    )
    return ApiResponse(data=summary)
