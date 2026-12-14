# -*- coding: utf-8 -*-
"""员工 CRUD 接口。"""

from __future__ import annotations

import math

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Employee, User
from ..schemas import (
    ApiResponse,
    EmployeeCreate,
    EmployeeOut,
    EmployeeUpdate,
    PageResult,
    StatusLiteral,
)

router = APIRouter(
    prefix="/api/employees",
    tags=["员工管理"],
    dependencies=[Depends(get_current_user)],  # 整个路由组都需要登录
)


def _get_employee_or_404(db: Session, employee_id: int) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"员工不存在：id={employee_id}"
        )
    return employee


@router.get("", response_model=ApiResponse[PageResult[EmployeeOut]], summary="员工列表")
def list_employees(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(10, ge=1, le=100, description="每页条数，默认 10"),
    name: str | None = Query(None, max_length=20, description="按姓名模糊搜索"),
    department: str | None = Query(None, max_length=50, description="按部门精确筛选"),
    employee_status: StatusLiteral | None = Query(
        None, alias="status", description="按状态筛选：在职 / 离职"
    ),
    db: Session = Depends(get_db),
) -> ApiResponse[PageResult[EmployeeOut]]:
    """支持按姓名搜索、按部门/状态筛选，并分页返回。"""
    conditions = []
    if name and name.strip():
        conditions.append(Employee.name.ilike(f"%{name.strip()}%"))
    if department and department.strip():
        conditions.append(Employee.department == department.strip())
    if employee_status:
        conditions.append(Employee.status == employee_status)

    count_stmt = select(func.count(Employee.id))
    list_stmt = select(Employee)
    for condition in conditions:
        count_stmt = count_stmt.where(condition)
        list_stmt = list_stmt.where(condition)

    total = db.scalar(count_stmt) or 0
    employees = db.scalars(
        list_stmt.order_by(Employee.id.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()

    return ApiResponse(
        data=PageResult(
            total=total,
            page=page,
            page_size=page_size,
            pages=math.ceil(total / page_size) if total else 0,
            items=[EmployeeOut.model_validate(employee) for employee in employees],
        )
    )


@router.get("/{employee_id}", response_model=ApiResponse[EmployeeOut], summary="员工详情")
def get_employee(employee_id: int, db: Session = Depends(get_db)) -> ApiResponse[EmployeeOut]:
    """查询单个员工，不存在返回 404。"""
    return ApiResponse(data=EmployeeOut.model_validate(_get_employee_or_404(db, employee_id)))


@router.post(
    "",
    response_model=ApiResponse[EmployeeOut],
    status_code=status.HTTP_201_CREATED,
    summary="新增员工",
)
def create_employee(
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApiResponse[EmployeeOut]:
    """新增员工；工号唯一，手机号/入职日期/姓名由 Pydantic 校验。"""
    exists = db.scalar(select(Employee).where(Employee.emp_no == payload.emp_no))
    if exists is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"工号已存在：{payload.emp_no}",
        )

    employee = Employee(**payload.model_dump())
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return ApiResponse(msg=f"新增成功（操作人：{current_user.display_name}）", data=EmployeeOut.model_validate(employee))


@router.put("/{employee_id}", response_model=ApiResponse[EmployeeOut], summary="更新员工")
def update_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    db: Session = Depends(get_db),
) -> ApiResponse[EmployeeOut]:
    """部分更新：只传需要修改的字段。"""
    employee = _get_employee_or_404(db, employee_id)
    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="没有需要更新的字段")

    new_emp_no = updates.get("emp_no")
    if new_emp_no and new_emp_no != employee.emp_no:
        duplicated = db.scalar(select(Employee).where(Employee.emp_no == new_emp_no))
        if duplicated is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=f"工号已存在：{new_emp_no}"
            )

    for field, value in updates.items():
        setattr(employee, field, value)
    db.commit()
    db.refresh(employee)
    return ApiResponse(msg="更新成功", data=EmployeeOut.model_validate(employee))


@router.delete("/{employee_id}", response_model=ApiResponse[dict], summary="删除员工")
def delete_employee(employee_id: int, db: Session = Depends(get_db)) -> ApiResponse[dict]:
    """删除员工，不存在返回 404。"""
    employee = _get_employee_or_404(db, employee_id)
    db.delete(employee)
    db.commit()
    return ApiResponse(msg="删除成功", data={"id": employee_id})
