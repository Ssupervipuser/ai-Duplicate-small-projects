# Todo List 待办事项管理应用

## 项目简介

基于 FastAPI + SQLite + Vanilla JS 的待办事项管理应用。支持任务的创建、编辑、删除、完成状态切换，以及分类管理和标签管理。前端为纯 HTML/CSS/JavaScript，无任何外部依赖。

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | FastAPI |
| 数据库 | SQLite + SQLAlchemy ORM |
| 数据校验 | Pydantic v2 |
| 前端 | Vanilla HTML / CSS / JavaScript |
| 测试 | pytest + httpx (AsyncClient) |

## 项目结构

```
todo-list/
├── backend/
│   ├── main.py              # FastAPI 应用入口，路由注册 + 静态文件挂载
│   ├── database.py           # SQLAlchemy 引擎、SessionLocal、get_db 依赖
│   ├── models.py             # ORM 模型：Todo、Category、Tag + 关联表
│   ├── schemas.py            # Pydantic v2 请求/响应模型
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── todos.py          # 任务 CRUD + 标签关联
│   │   ├── categories.py     # 分类 CRUD
│   │   └── tags.py           # 标签 CRUD
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py       # 测试夹具（内存数据库、会话）
│   │   ├── test_todos.py     # 22 个测试用例
│   │   ├── test_categories.py# 12 个测试用例
│   │   └── test_tags.py      # 7 个测试用例
│   ├── static/
│   │   ├── index.html        # 前端 HTML 页面
│   │   ├── style.css         # 前端样式
│   │   └── app.js            # 前端交互逻辑
│   ├── requirements.txt      # Python 依赖
│   └── todos.db              # SQLite 数据库文件（运行时自动生成）
└── README.md
```

## 快速开始

```bash
# 1. 安装后端依赖
cd backend
pip install -r requirements.txt

# 2. 启动开发服务器
uvicorn main:app --reload

# 3. 打开浏览器访问
# http://localhost:8000
```

服务器启动后，浏览器会自动加载前端页面。页面加载时自动从 API 获取任务列表、分类和标签数据。

## API 概览

所有 API 端点前缀为 `/api/v1`。

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/todos | 任务列表（支持 `?category_id=`、`?tag_id=`、`?completed=` 过滤） |
| POST | /api/v1/todos | 创建任务 |
| GET | /api/v1/todos/{id} | 任务详情 |
| PUT | /api/v1/todos/{id} | 更新任务（标题、完成状态、分类） |
| DELETE | /api/v1/todos/{id} | 删除任务 |
| POST | /api/v1/todos/{id}/tags | 添加标签（支持自动创建新标签） |
| DELETE | /api/v1/todos/{id}/tags/{tag_id} | 移除标签 |
| GET | /api/v1/categories/ | 分类列表 |
| POST | /api/v1/categories/ | 创建分类 |
| PUT | /api/v1/categories/{id} | 更新分类 |
| DELETE | /api/v1/categories/{id} | 删除分类（关联任务分类置空） |
| GET | /api/v1/tags | 标签列表 |
| POST | /api/v1/tags | 创建标签 |
| DELETE | /api/v1/tags/{id} | 删除标签（级联清理关联表） |

## 运行测试

```bash
cd backend
python -m pytest tests/ -v
```

当前共 44 个测试用例，全部通过（14 个分类测试 + 8 个标签测试 + 22 个任务测试）。

## 功能范围

### V1 已支持的功能

- 任务的增删改查
- 任务完成状态切换
- 按分类、标签、完成状态过滤任务
- 分类管理（增删改）
- 标签管理（增删改 + 自动去重创建）
- 标签与任务的关联和解除
- 前端单页应用（纯原生实现）
- 标签颜色自动分配
- Toast 通知提示

### 明确不支持的功能（V1 范围外）

- **无用户认证** — 所有操作无需登录，无用户隔离
- **无响应式设计** — 当前仅适配桌面端，不支持移动端
- **无 WebSocket** — 不支持实时推送和多端同步
- **无分页** — 任务列表一次性返回全部数据
- **无 Docker** — 需本地安装 Python 环境运行
- **无数据库迁移工具** — 未集成 Alembic，数据库表结构变更需手动重建
- **无单元测试覆盖** — 当前仅有集成测试
