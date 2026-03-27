# AgentForge 产品愿景文档

## 产品定位

AgentForge 是一个企业级多Agent信息同源协作框架，解决企业部署多个AI Agent时的知识一致性、权限管控、决策可追溯性问题。

## 目标用户

| 用户角色 | 需求 |
|---------|------|
| 企业IT架构师 | 需要统一管理多Agent的知识接入和权限 |
| AI应用开发者 | 需要快速搭建有权限管控的多Agent系统 |
| 企业安全/合规 | 需要审计所有Agent决策的完整链路 |
| 方案集成商 | 需要可二次开发的Agent协作平台 |

## V0.2 版本目标（本次迭代）

在V0.1核心框架基础上，完成从"可用"到"可部署"的跨越：

### Epic 1: FastAPI REST Server
让非Python客户端也能通过HTTP接入AgentForge，提供标准REST API。

### Epic 2: Redis Sync Backend
替换内存pub/sub为Redis，支持跨进程/跨机器的知识同步。

### Epic 3: LangChain/Dify Adapter
一行代码让现有Agent框架接入AgentForge知识层。

### Epic 4: Web Dashboard
可视化管理知识源、权限、审计日志——ToB客户演示的核心武器。

## 成功标准

- [ ] FastAPI Server 可独立运行，提供完整REST API
- [ ] Redis后端可在docker-compose中一键启动
- [ ] LangChain Tool 可在3行代码内接入
- [ ] Web Dashboard 可实时展示知识/权限/审计数据
- [ ] 所有新功能有测试覆盖
- [ ] 端到端Demo可一键运行
