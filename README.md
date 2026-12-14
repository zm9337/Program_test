# 开发题 3 · 模拟商单：公司员工管理平台（25 分）

小型公司内部员工管理系统。老板 / 行政用来登记员工信息、查看部门统计。
前端 **原生 HTML + CSS + JavaScript**（无 Vue/React），后端 FastAPI，数据库 SQLite。

## 一、快速开始

```bash
cd 开发题3

# Windows
powershell -ExecutionPolicy Bypass -File .\run.ps1

# macOS / Linux / Git Bash
bash run.sh
```

不想用脚本也可以两条命令：

```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8001
```

打开 http://127.0.0.1:8001/ ，使用默认账号登录：

| 账号 | 密码 |
| --- | --- |
| `admin` | `admin123` |

接口文档：http://127.0.0.1:8001/docs

## 二、技术栈

| 层 | 选型 |
| --- | --- |
| 前端 | 原生 HTML5 / CSS3 / ES6（fetch、async-await、事件委托），无任何框架与构建工具 |
| 后端 | FastAPI 0.115.6 + Uvicorn 0.34.0 |
| ORM | SQLAlchemy 2.0.36（`Mapped` / `mapped_column` / `select()` 2.0 风格） |
| 数据库 | SQLite（`backend/employee.db`，首次启动自动创建） |
| 校验 | Pydantic 2.10.4 |
| 鉴权 | HMAC-SHA256 签名的自包含 Token（结构类似 JWT，仅用标准库实现）+ Bearer 请求头 |
| 密码 | pbkdf2_sha256，260000 次迭代 + 每用户随机盐，数据库中不存明文 |

## 三、目录结构

```
开发题3/
├── backend/                     # 后端（Python 包）
│   ├── main.py                  # 入口：建表、CORS、统一异常、路由注册、静态托管
│   ├── config.py                # 路径 / 密钥 / 默认账号 / 枚举
│   ├── database.py              # 引擎、Session、Base、get_db 依赖
│   ├── models.py                # users / employees 两张表
│   ├── schemas.py               # Pydantic 模型（含手机号、日期校验）
│   ├── security.py              # 密码哈希 + Token 签发/校验
│   ├── deps.py                  # Bearer 鉴权依赖
│   ├── seed.py                  # 初始化默认管理员 + 18 条演示员工
│   ├── response.py              # 统一 success() / error()
│   └── routers/
│       ├── auth.py              # 登录 / 退出 / 当前用户
│       ├── employees.py         # 员工 CRUD（搜索 / 筛选 / 分页）
│       ├── meta.py              # 部门下拉列表
│       └── stats.py             # 部门统计
├── frontend/                    # 前端（纯静态，后端直接托管）
│   ├── login.html               # 登录页
│   ├── index.html               # 员工列表页
│   ├── stats.html               # 部门统计页
│   ├── css/style.css            # 全部样式（手写，无框架）
│   └── js/
│       ├── api.js               # fetch 封装 + 登录态 + 401 自动跳转
│       ├── ui.js                # 登录守卫、顶栏、Toast、确认弹窗、转义
│       ├── login.js             # 登录页逻辑
│       ├── employees.js         # 列表 / 搜索 / 筛选 / 分页 / 弹窗增删改
│       └── stats.js             # 统计页渲染
├── run.sh / run.ps1             # 一键启动
├── smoke_test.py                # 24 项自测（登录 → CRUD → 统计 → 静态页）
├── 运行结果.txt                 # 自测实际输出
├── requirements.txt             # 版本已锁定
└── README.md
```

## 四、接口列表

除登录外，所有接口都需要请求头 `Authorization: Bearer <token>`。

| 方法 | 路径 | 功能 |
| --- | --- | --- |
| POST | `/api/auth/login` | 登录，返回 token（8 小时有效） |
| POST | `/api/auth/logout` | 退出登录（前端同时清除本地 token） |
| GET | `/api/auth/me` | 当前登录用户 |
| GET | `/api/employees` | 列表：`page`、`page_size`（默认 10）、`name` 模糊、`department` 精确、`status` 精确 |
| GET | `/api/employees/{id}` | 员工详情，不存在 404 |
| POST | `/api/employees` | 新增（工号唯一，201） |
| PUT | `/api/employees/{id}` | 部分更新 |
| DELETE | `/api/employees/{id}` | 删除 |
| GET | `/api/departments` | 部门下拉列表 |
| GET | `/api/stats/departments` | 部门人数 / 在职人数 / 平均入职时长 |
| GET | `/api/health` | 健康检查 |

统一返回格式：`{"code": 0, "msg": "ok", "data": ...}`，出错时 `code` 非 0（400 / 401 / 404 / 422 / 500）。

## 五、功能实现对照

| 需求 | 实现 |
| --- | --- |
| 登录页，账号 admin / 密码 admin123 | `POST /api/auth/login`；密码用 pbkdf2 哈希比对，错误时提示「账号或密码错误」 |
| 登录成功存 token，未登录跳回登录页 | token 存 `localStorage`；`ui.requireLogin()` 在列表页/统计页入口校验；接口返回 401 时自动清 token 并跳转 `login.html` |
| 员工列表：工号/姓名/部门/职位/手机号/入职日期/状态 | `index.html` 表格 8 列（含操作列） |
| 按姓名搜索、按部门筛选 | 姓名 `ilike` 模糊（300ms 防抖）、部门/状态下拉筛选，后端 SQL 条件下推 |
| 分页每页 10 条 | 后端 `offset/limit` + `total/pages`，前端生成页码与上一页/下一页 |
| 每行「编辑」「删除」 | 事件委托处理；编辑复用同一弹窗回填数据；删除走自定义确认弹窗 |
| 新增/编辑弹窗 + 表单校验 | 手机号 `^1\d{10}$`（11 位）、入职日期不能晚于今天、姓名/部门/职位非空、工号 2-20 位；前端即时校验 + 后端 Pydantic 兜底（422 字段级错误会回填到对应输入框） |
| 部门统计页 | 汇总卡片（总人数 / 在职 / 部门数）+ 纯 CSS 柱状图 + 明细表（含平均入职时长对比条） |
| 退出登录 | 顶部「退出登录」调接口后清空 localStorage 并跳回登录页 |
| 前后端分离 | `backend/` 与 `frontend/` 完全分离，后端以静态目录方式托管前端，保证一键启动；也可单独用任意静态服务器托管 `frontend/`，只需同源或将 `api.js` 中的请求地址指向后端 |

## 六、设计与安全要点

- **不硬编码敏感信息**：密钥可用环境变量 `APP_SECRET_KEY` 覆盖，token 有效期可用 `APP_TOKEN_TTL_HOURS` 调整；数据库密码/API key 一概没有。
- **防 XSS**：所有渲染到表格/图表的文本都经过 `ui.escapeHtml()` 转义。
- **防 SQL 注入**：查询全部使用 ORM 表达式与参数绑定，无字符串拼接。
- **防账号枚举**：用户名不存在与密码错误返回同一条提示。
- **常量时间比较**：密码与 token 签名都用 `hmac.compare_digest`。
- **重复启动安全**：建表 + 「表为空才初始化」，多次重启不会重复插入管理员或演示数据。

## 七、自测结果

```bash
# 服务启动后，另开终端
python smoke_test.py
```

实际输出见 [运行结果.txt](运行结果.txt)：**通过 24 项，失败 0 项**，覆盖未登录拦截、错误密码、登录、分页（18 条 / 每页 10 条）、姓名搜索、部门筛选、状态筛选、手机号校验、日期校验、新增、工号重复、更新、部门统计、部门列表、删除、删除后 404、5 个静态页面可访问、退出登录。

前端另外用浏览器实际走通了：登录 → 列表 10 行 → 打开「新增员工」弹窗（七个字段齐全）→ 统计页 5 个部门柱状图与表格。

## 八、常见问题

- **端口被占用**：`uvicorn backend.main:app --port 8002`，页面地址同步改为 8002。
- **想重置数据**：删除 `backend/employee.db` 后重启，会自动重建并重新灌入 18 条演示数据。
- **用 `file://` 直接打开 HTML**：会因同源策略导致接口 404，请通过后端地址访问（推荐），或改 `js/api.js` 里的请求地址为 `http://127.0.0.1:8001`。
