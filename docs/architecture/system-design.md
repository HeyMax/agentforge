# AgentForge V0.2 系统架构设计

## 整体架构

```
                     ┌──────────────────────┐
                     │    Web Dashboard     │  ← Epic 4
                     │  (HTML+JS, 内嵌)     │
                     └──────────┬───────────┘
                                │
                     ┌──────────▼───────────┐
                     │   FastAPI Server     │  ← Epic 1
                     │  /api/v1/...         │
                     │  ┌─────────────────┐ │
                     │  │  REST Endpoints │ │
                     │  │  WebSocket(sync)│ │
                     │  └────────┬────────┘ │
                     └───────────┼──────────┘
                                 │
          ┌──────────────────────┼──────────────────────┐
          │                      │                      │
┌─────────▼─────────┐ ┌─────────▼─────────┐ ┌─────────▼─────────┐
│  Knowledge Layer   │ │ Permission Layer  │ │ Observability     │
│  Registry+Version  │ │ Policy+Enforcer   │ │ Trace+Audit       │
└─────────┬─────────┘ └───────────────────┘ └───────────────────┘
          │
┌─────────▼─────────┐
│   Sync Layer       │
│  ┌───────────────┐ │
│  │ Memory Backend│ │  ← 现有
│  │ Redis Backend │ │  ← Epic 2
│  └───────────────┘ │
└───────────────────┘
          │
┌─────────▼─────────┐
│   Adapters         │  ← Epic 3
│  ┌───────────────┐ │
│  │ LangChain Tool│ │
│  │ Dify Plugin   │ │
│  └───────────────┘ │
└───────────────────┘
```

## Epic 1: FastAPI REST Server

### 设计决策
- 内嵌在agentforge包内，`agentforge.server`模块
- 单进程，依赖FastAPI + Uvicorn
- 全局单例Registry/Enforcer/Broadcaster/Tracer/Audit
- 提供 `/docs` Swagger UI

### API设计

```
GET    /api/v1/sources                  # 列出知识源
POST   /api/v1/sources                  # 注册知识源
GET    /api/v1/sources/{id}             # 获取知识源详情
PUT    /api/v1/sources/{id}             # 更新知识源内容
DELETE /api/v1/sources/{id}             # 注销知识源
GET    /api/v1/sources/{id}/versions    # 获取版本历史

GET    /api/v1/policies                 # 获取权限策略
PUT    /api/v1/policies                 # 更新权限策略
POST   /api/v1/policies/check          # 检查权限

POST   /api/v1/agents                  # 注册Agent
POST   /api/v1/agents/{id}/query       # Agent查询知识
GET    /api/v1/agents/{id}/traces      # 获取Agent决策轨迹

POST   /api/v1/approvals               # 创建审批请求
PUT    /api/v1/approvals/{id}          # 审批决策
GET    /api/v1/approvals/pending       # 待审批列表

GET    /api/v1/audit                   # 审计日志查询
GET    /api/v1/stats                   # 系统统计
```

### 文件结构
```
agentforge/server/
├── __init__.py
├── app.py          # FastAPI app工厂 + 全局状态
├── routes/
│   ├── __init__.py
│   ├── sources.py  # 知识源CRUD
│   ├── policies.py # 权限管理
│   ├── agents.py   # Agent管理+查询
│   ├── approvals.py# 审批工作流
│   └── audit.py    # 审计+统计
└── schemas.py      # Pydantic请求/响应模型
```

## Epic 2: Redis Sync Backend

### 设计决策
- 抽象 `SyncBackend` 接口，Memory 和 Redis 都实现它
- Redis使用 Pub/Sub 做实时通知
- 可选依赖：`pip install agentforge[redis]`

### 文件结构
```
agentforge/sync/
├── backend.py      # SyncBackend抽象基类
├── memory.py       # 内存实现（从现有broadcaster重构）
└── redis.py        # Redis实现
```

## Epic 3: LangChain/Dify Adapter

### 设计决策
- LangChain: 实现为 `BaseTool` 子类，可直接注入Agent
- Dify: 提供插件描述JSON + HTTP对接（依赖Epic 1的API）
- 可选依赖：`pip install agentforge[langchain]`

### 文件结构
```
agentforge/adapters/
├── __init__.py
├── langchain_tool.py  # LangChain BaseTool 实现
└── dify_plugin.py     # Dify 插件适配
```

## Epic 4: Web Dashboard

### 设计决策
- **纯前端内嵌**：单HTML文件 + 内联CSS/JS，由FastAPI serve
- 不引入Node.js/React等构建工具，保持零依赖
- 使用 Chart.js CDN 做图表
- 通过 fetch 调用 Epic 1 的 REST API

### 页面设计
```
Dashboard (首页)
├── 系统概览卡片：知识源数量、Agent数量、审计事件数
├── 实时事件流
└── 权限拒绝趋势图

Knowledge (知识管理)
├── 知识源列表（支持标签过滤）
├── 知识源详情（内容、版本历史）
└── 注册新知识源

Permissions (权限管理)
├── 角色-权限矩阵
└── 访问日志

Approvals (审批中心)
├── 待审批列表
└── 审批历史

Audit (审计日志)
├── 事件列表（支持过滤）
└── 事件统计图表
```

### 文件结构
```
agentforge/server/
└── static/
    └── index.html    # 单文件Dashboard
```

## 依赖管理

```toml
[project.optional-dependencies]
server = ["fastapi>=0.100", "uvicorn>=0.20"]
redis = ["redis>=5.0"]
langchain = ["langchain-core>=0.2"]
all = ["agentforge[server,redis,langchain]"]
```

## 实现顺序

Epic 1 (FastAPI) → Epic 2 (Redis) → Epic 3 (Adapters) → Epic 4 (Dashboard)

原因：
- Epic 2 需要重构sync层接口，与Epic 1独立
- Epic 3 的Dify适配依赖Epic 1的API
- Epic 4 完全依赖Epic 1的API
