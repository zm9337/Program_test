# -*- coding: utf-8 -*-
"""数据库初始化：建表 + 默认管理员 + 员工演示数据。"""

from __future__ import annotations

import logging
from datetime import date

from sqlalchemy import func, select

from .config import DEFAULT_ADMIN_PASSWORD, DEFAULT_ADMIN_USERNAME
from .database import Base, SessionLocal, engine
from .models import Employee, User
from .security import hash_password

logger = logging.getLogger("employee-platform")

# 演示用员工数据（覆盖 5 个部门、在职/离职两种状态、跨越多年入职时间）
SEED_EMPLOYEES = [
    ("E1001", "张伟", "技术部", "后端工程师", "13800000001", date(2019, 3, 11), "在职"),
    ("E1002", "李静", "技术部", "前端工程师", "13800000002", date(2020, 7, 1), "在职"),
    ("E1003", "王强", "技术部", "测试工程师", "13800000003", date(2021, 5, 17), "在职"),
    ("E1004", "赵敏", "技术部", "架构师", "13800000004", date(2016, 9, 5), "在职"),
    ("E1005", "陈磊", "技术部", "运维工程师", "13800000005", date(2022, 2, 21), "离职"),
    ("E1006", "周涛", "技术部", "后端工程师", "13800000006", date(2023, 8, 14), "在职"),
    ("E2001", "刘洋", "产品部", "产品经理", "13900000001", date(2020, 4, 6), "在职"),
    ("E2002", "孙悦", "产品部", "产品助理", "13900000002", date(2022, 11, 1), "在职"),
    ("E2003", "吴楠", "产品部", "UI 设计师", "13900000003", date(2021, 6, 15), "在职"),
    ("E2004", "郑爽", "产品部", "交互设计师", "13900000004", date(2024, 3, 4), "离职"),
    ("E3001", "冯超", "市场部", "市场专员", "13700000001", date(2021, 9, 13), "在职"),
    ("E3002", "许晴", "市场部", "品牌经理", "13700000002", date(2019, 12, 2), "在职"),
    ("E3003", "何伟", "市场部", "渠道经理", "13700000003", date(2023, 1, 9), "在职"),
    ("E4001", "曹娜", "人事部", "HRBP", "13600000001", date(2020, 8, 24), "在职"),
    ("E4002", "邓超", "人事部", "招聘专员", "13600000002", date(2024, 6, 3), "在职"),
    ("E5001", "范冰", "财务部", "会计", "13500000001", date(2018, 5, 28), "在职"),
    ("E5002", "秦岚", "财务部", "出纳", "13500000002", date(2022, 4, 18), "在职"),
    ("E5003", "袁泉", "财务部", "财务经理", "13500000003", date(2017, 10, 30), "在职"),
]


def init_database() -> None:
    """建表并灌入初始数据（已存在则跳过，保证重复启动安全）。"""
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        # 1) 默认管理员
        admin = db.scalar(select(User).where(User.username == DEFAULT_ADMIN_USERNAME))
        if admin is None:
            db.add(
                User(
                    username=DEFAULT_ADMIN_USERNAME,
                    password_hash=hash_password(DEFAULT_ADMIN_PASSWORD),
                    display_name="系统管理员",
                )
            )
            db.commit()
            logger.info("已创建默认管理员：%s", DEFAULT_ADMIN_USERNAME)

        # 2) 员工演示数据
        count = db.scalar(select(func.count(Employee.id))) or 0
        if count == 0:
            db.add_all(
                [
                    Employee(
                        emp_no=emp_no,
                        name=name,
                        department=department,
                        position=position,
                        phone=phone,
                        hire_date=hire_date,
                        status=status,
                    )
                    for emp_no, name, department, position, phone, hire_date, status in SEED_EMPLOYEES
                ]
            )
            db.commit()
            logger.info("已插入 %d 条演示员工数据", len(SEED_EMPLOYEES))
        else:
            logger.info("员工表已有 %d 条数据，跳过初始化", count)
