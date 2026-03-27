# AgentForge V0.2 Epic & Story 拆解

## Epic 1: FastAPI REST Server

### Story 1.1: Pydantic Schemas
- 定义所有请求/响应的Pydantic模型
- AC: 覆盖知识源CRUD、权限检查、Agent查询、审批、审计

### Story 1.2: App Factory + Global State
- FastAPI app工厂函数，初始化全局Registry/Enforcer等
- AC: `create_app()` 返回可运行的FastAPI实例

### Story 1.3: Knowledge Source Routes
- GET/POST/PUT/DELETE /api/v1/sources
- GET /api/v1/sources/{id}/versions
- AC: 全部CRUD可通过Swagger测试

### Story 1.4: Permission Routes
- GET/PUT /api/v1/policies
- POST /api/v1/policies/check
- AC: 可通过API配置角色权限

### Story 1.5: Agent Routes
- POST /api/v1/agents (注册)
- POST /api/v1/agents/{id}/query (查询知识)
- GET /api/v1/agents/{id}/traces (轨迹)
- AC: Agent可通过HTTP注册并查询知识

### Story 1.6: Approval Routes
- POST /api/v1/approvals
- PUT /api/v1/approvals/{id}
- GET /api/v1/approvals/pending
- AC: 完整审批流可通过API完成

### Story 1.7: Audit Routes
- GET /api/v1/audit
- GET /api/v1/stats
- AC: 可查询审计日志和系统统计

### Story 1.8: Server Tests
- 所有API端点的集成测试
- AC: pytest通过，覆盖正常+异常场景

---

## Epic 2: Redis Sync Backend

### Story 2.1: SyncBackend Abstract Interface
- 抽象基类定义publish/subscribe/unsubscribe
- 重构现有MemoryBackend实现该接口
- AC: 现有测试不受影响

### Story 2.2: Redis Backend Implementation
- 实现RedisSyncBackend
- AC: 可连接Redis进行pub/sub

### Story 2.3: Backend Factory + Configuration
- 工厂函数根据配置选择backend
- AC: `create_sync_backend("redis", url=...)` 可用

### Story 2.4: Redis Tests
- AC: 有mock Redis的单元测试 + docker集成测试说明

---

## Epic 3: LangChain/Dify Adapter

### Story 3.1: LangChain Tool
- 继承BaseTool，实现knowledge查询工具
- AC: 可注入LangChain Agent使用

### Story 3.2: Dify Plugin Spec
- 生成Dify插件描述JSON
- HTTP对接FastAPI
- AC: 有对接文档

### Story 3.3: Adapter Tests
- AC: LangChain Tool单元测试通过

---

## Epic 4: Web Dashboard

### Story 4.1: Dashboard Layout + Overview
- HTML骨架 + CSS布局
- 系统概览卡片
- AC: 页面可在浏览器打开，显示基础布局

### Story 4.2: Knowledge Management Page
- 知识源列表、详情、版本历史
- AC: 可通过页面查看所有知识源

### Story 4.3: Permission & Audit Page
- 权限矩阵、审计日志表格
- AC: 可查看权限配置和审计事件

### Story 4.4: Approval Center
- 待审批列表 + 一键审批/拒绝
- AC: 可通过页面完成审批操作

### Story 4.5: Static File Serving
- FastAPI mount静态文件
- AC: 访问 / 返回Dashboard页面
