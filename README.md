# AgentForge

**企业级多Agent信息同源协作框架**

[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-green.svg)](https://python.org)

[English](#english) | [中文](#中文)

---

## 中文

### 解决什么问题？

当企业部署多个AI Agent（销售助手、客服机器人、财务分析师...），会遇到：

- **知识不一致**：每个Agent各自接入数据源，同一个问题给出不同答案
- **权限不受控**：客服Agent能看到财务数据，销售Agent能访问HR薪资
- **决策不可追溯**：Agent做了什么决策、基于什么知识、谁批准的——全是黑箱
- **变更不同步**：产品价格更新了，销售Agent还在报旧价格

**AgentForge 就是解决这些问题的。**

### 核心架构

```
┌─────────────────────────────────────────────┐
│           Knowledge Registry                │
│     (统一知识注册中心 + 版本管理)              │
│  ┌──────────┬──────────┬──────────┐         │
│  │ 产品文档  │ 公司SOP  │ 客户数据  │         │
│  └────┬─────┴────┬─────┴────┬─────┘         │
│       └──────────┼──────────┘               │
│          Permission Enforcer                │
│        (RBAC 权限网关 + 审计)                │
└──────────┬───────────┬──────────────────────┘
           │           │
  ┌────────▼──┐  ┌─────▼────────┐
  │ Sales Bot │  │   CS Bot     │    ← ForgeAgent
  │ role:sales│  │ role:cs      │    ← 自动走权限校验
  └─────┬─────┘  └──────┬───────┘
        │               │
   Decision Trace   Approval Workflow
   (决策全链路追踪)  (人类审批节点)
```

### 五大核心模块

| 模块 | 功能 | 解决的问题 |
|------|------|-----------|
| **Knowledge Registry** | 知识源注册/发现/版本管理 | 信息同源 |
| **Permission Enforcer** | RBAC权限策略 + 访问拦截 | 数据安全 |
| **Knowledge Sync** | 知识变更广播 + Agent订阅 | 实时同步 |
| **Approval Workflow** | 人类审批节点 + 多级审批链 | 风险管控 |
| **Observability** | 决策追踪 + 审计日志 | 可追溯性 |

### 快速开始

```bash
git clone https://github.com/HeyMax/agentforge.git
cd agentforge

# 运行快速示例
PYTHONPATH=. python3 examples/quickstart.py

# 运行企业级完整示例
PYTHONPATH=. python3 examples/enterprise_demo.py

# 运行测试
python3 -m pytest tests/ -v
```

### 代码示例

```python
from agentforge import (
    KnowledgeRegistry, KnowledgeSource, SourceType,
    AccessPolicy, PermissionEnforcer, ForgeAgent,
)
from agentforge.permissions.policy import AccessRule, Permission

# 1. 创建统一知识注册中心
registry = KnowledgeRegistry()
registry.register(KnowledgeSource(
    name="产品目录",
    source_type=SourceType.DOCUMENT,
    content={"products": [...]},
    tags=["product", "sales"],
))

# 2. 定义RBAC权限
policy = AccessPolicy()
policy.add_role("sales", AccessRule(
    allowed_tags=["product", "sales"],
    permissions=[Permission.READ],
    denied_tags=["financial"],
))

# 3. 创建Agent（自动带权限校验 + 审计追踪）
agent = ForgeAgent(
    name="Sales Bot",
    role="sales",
    registry=registry,
    enforcer=PermissionEnforcer(policy),
)

# 4. 查询知识（自动过滤无权限数据、记录审计日志）
results = agent.query_knowledge(tags=["product"])
```

### 项目结构

```
agentforge/
├── registry/        # 知识注册中心（注册/发现/版本管理）
├── permissions/     # 权限管理（RBAC策略/执行引擎）
├── sync/            # 知识同步（变更广播/Agent订阅）
├── approval/        # 审批工作流（审批节点/流程引擎）
├── observability/   # 可观测性（决策追踪/审计日志）
└── agent/           # Agent基类（统一知识访问接口）
```

### Roadmap

- [ ] FastAPI REST Server — 提供HTTP API接入
- [ ] Redis/Kafka 消息总线 — 生产级知识同步
- [ ] 数据库持久化 — PostgreSQL/SQLite后端
- [ ] LangChain/Dify集成 — 与主流Agent框架对接
- [ ] MCP协议适配 — 兼容Model Context Protocol
- [ ] Web管理界面 — 可视化知识/权限/审计管理
- [ ] 多租户支持 — 企业级SaaS部署

---

## English

### What Problem Does It Solve?

When enterprises deploy multiple AI Agents, they face:

- **Knowledge inconsistency**: Each agent connects to different data sources, giving conflicting answers
- **Uncontrolled permissions**: A customer service agent can see financial data
- **Untraceable decisions**: What knowledge was used? Who approved? It's a black box
- **Stale information**: Product prices updated, but agents still quote old prices

**AgentForge solves all of these.**

### Core Features

| Module | Function | Problem Solved |
|--------|----------|---------------|
| **Knowledge Registry** | Source registration, discovery, versioning | Single source of truth |
| **Permission Enforcer** | RBAC policies + access interception | Data security |
| **Knowledge Sync** | Change broadcasting + agent subscription | Real-time sync |
| **Approval Workflow** | Human approval nodes + multi-step chains | Risk control |
| **Observability** | Decision tracing + audit logging | Full traceability |

### Quick Start

```bash
git clone https://github.com/HeyMax/agentforge.git
cd agentforge
PYTHONPATH=. python3 examples/quickstart.py
```

### License

Apache License 2.0 — See [LICENSE](LICENSE) for details.
