# -*- coding: utf-8 -*-
"""员工管理平台自测脚本（仅用标准库）。

覆盖：登录鉴权 → 列表分页 → 搜索筛选 → 新增校验 → 增删改 → 部门统计。

用法：
    1) 先启动服务：uvicorn backend.main:app --port 8001
    2) python smoke_test.py
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "http://127.0.0.1:8001"
PASSED = 0
FAILED = 0
TOKEN = ""


def request(method: str, path: str, payload: dict | None = None, token: str | None = None):
    """返回 (HTTP 状态码, 响应 JSON)。"""
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token

    req = urllib.request.Request(
        BASE_URL + urllib.parse.quote(path, safe="/?&=%"), data=data, headers=headers, method=method
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            status = resp.status
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:  # 4xx / 5xx 也走这里
        status = exc.code
        raw = exc.read().decode("utf-8", errors="replace")

    try:
        return status, json.loads(raw)
    except json.JSONDecodeError:
        # 静态页面返回 HTML，这里只关心状态码
        return status, {"raw": raw[:120]}


def check(name: str, condition: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if condition:
        PASSED += 1
        print(f"[PASS] {name} {detail}")
    else:
        FAILED += 1
        print(f"[FAIL] {name} {detail}")


def main() -> int:
    global TOKEN

    # 1. 未登录访问后台接口 -> 401
    status, body = request("GET", "/api/employees")
    check("未登录访问员工列表被拦截（401）", status == 401 and body["code"] == 401, f"-> {body['msg']}")

    # 2. 密码错误 -> 401
    status, body = request(
        "POST", "/api/auth/login", {"username": "admin", "password": "wrong-password"}, token=None
    )
    check("错误密码登录失败（401）", status == 401 and body["code"] == 401, f"-> {body['msg']}")

    # 3. 正确登录
    status, body = request(
        "POST", "/api/auth/login", {"username": "admin", "password": "admin123"}
    )
    TOKEN = (body.get("data") or {}).get("token", "")
    check("admin / admin123 登录成功", status == 200 and body["code"] == 0 and bool(TOKEN))

    # 4. 当前用户
    status, body = request("GET", "/api/auth/me", token=TOKEN)
    check("获取当前登录用户", status == 200 and (body.get("data") or {}).get("username") == "admin")

    # 5. 列表 + 分页（每页 10 条）
    status, body = request("GET", "/api/employees?page=1&page_size=10", token=TOKEN)
    page1 = body.get("data") or {}
    check(
        "员工列表分页（每页 10 条）",
        status == 200 and page1.get("page_size") == 10 and len(page1.get("items", [])) == 10,
        f"-> total={page1.get('total')}, pages={page1.get('pages')}",
    )

    # 6. 第二页
    status, body = request("GET", "/api/employees?page=2&page_size=10", token=TOKEN)
    page2 = body.get("data") or {}
    check("第二页有数据（共 18 条演示数据）", status == 200 and len(page2.get("items", [])) == 8,
          f"-> 第 2 页 {len(page2.get('items', []))} 条")

    # 7. 按姓名搜索
    status, body = request("GET", "/api/employees?name=张", token=TOKEN)
    names = [item["name"] for item in (body.get("data") or {}).get("items", [])]
    check("按姓名模糊搜索", status == 200 and len(names) >= 1 and all("张" in n for n in names), f"-> {names}")

    # 8. 按部门筛选
    status, body = request("GET", "/api/employees?department=技术部", token=TOKEN)
    depts = {item["department"] for item in (body.get("data") or {}).get("items", [])}
    check("按部门筛选", status == 200 and depts == {"技术部"}, f"-> {depts}")

    # 9. 按状态筛选
    status, body = request("GET", "/api/employees?status=离职", token=TOKEN)
    statuses = {item["status"] for item in (body.get("data") or {}).get("items", [])}
    check("按状态筛选", status == 200 and statuses == {"离职"}, f"-> {statuses}")

    # 10. 手机号非法 -> 422
    status, body = request(
        "POST", "/api/employees",
        {"emp_no": "T9001", "name": "测试甲", "department": "技术部", "position": "实习生",
         "phone": "1380000", "hire_date": "2025-01-01", "status": "在职"},
        token=TOKEN,
    )
    check("手机号非 11 位被校验拦截（422）", status == 422 and body["code"] == 422, f"-> {body['msg']}")

    # 11. 入职日期非法 -> 422
    status, body = request(
        "POST", "/api/employees",
        {"emp_no": "T9001", "name": "测试甲", "department": "技术部", "position": "实习生",
         "phone": "13800009001", "hire_date": "2099-01-01", "status": "在职"},
        token=TOKEN,
    )
    check("入职日期晚于今天被拦截（422）", status == 422 and body["code"] == 422, f"-> {body['msg']}")

    # 12. 新增成功
    status, body = request(
        "POST", "/api/employees",
        {"emp_no": "T9001", "name": "测试甲", "department": "测试部", "position": "实习生",
         "phone": "13800009001", "hire_date": "2025-01-01", "status": "在职"},
        token=TOKEN,
    )
    new_id = (body.get("data") or {}).get("id")
    check("新增员工成功（201）", status == 201 and body["code"] == 0 and bool(new_id), f"-> id={new_id}")

    # 13. 工号重复 -> 400
    status, body = request(
        "POST", "/api/employees",
        {"emp_no": "T9001", "name": "测试乙", "department": "测试部", "position": "实习生",
         "phone": "13800009002", "hire_date": "2025-01-01", "status": "在职"},
        token=TOKEN,
    )
    check("工号重复被拦截（400）", status == 400 and body["code"] == 400, f"-> {body['msg']}")

    # 14. 更新员工
    status, body = request(
        "PUT", f"/api/employees/{new_id}", {"position": "测试工程师", "status": "离职"}, token=TOKEN
    )
    updated = body.get("data") or {}
    check(
        "更新员工成功",
        status == 200 and updated.get("position") == "测试工程师" and updated.get("status") == "离职",
        f"-> {updated.get('position')} / {updated.get('status')}",
    )

    # 15. 部门统计
    status, body = request("GET", "/api/stats/departments", token=TOKEN)
    stats = body.get("data") or {}
    departments = stats.get("departments") or []
    check(
        "部门统计（人数 + 平均入职时长）",
        status == 200 and stats.get("total_employees", 0) >= 18 and len(departments) >= 5,
        f"-> {[(d['department'], d['headcount'], d['avg_years']) for d in departments[:3]]}",
    )

    # 16. 部门下拉列表
    status, body = request("GET", "/api/departments", token=TOKEN)
    check("部门下拉列表", status == 200 and "技术部" in (body.get("data") or []))

    # 17. 删除员工
    status, body = request("DELETE", f"/api/employees/{new_id}", token=TOKEN)
    check("删除员工成功", status == 200 and body["code"] == 0, f"-> {body['msg']}")

    # 18. 删除后再查 -> 404
    status, body = request("GET", f"/api/employees/{new_id}", token=TOKEN)
    check("删除后查询返回 404", status == 404)

    # 19. 前端页面可访问
    for page in ("/", "/login.html", "/index.html", "/stats.html", "/css/style.css"):
        status, _ = request("GET", page)
        check(f"静态页面 {page} 可访问", status == 200)

    # 20. 退出登录
    status, body = request("POST", "/api/auth/logout", token=TOKEN)
    check("退出登录", status == 200 and body["code"] == 0, f"-> {body['msg']}")

    print("-" * 50)
    print(f"通过 {PASSED} 项，失败 {FAILED} 项")
    return 0 if FAILED == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
