# AgentForge Architecture

## Design Principles

1. **Single Source of Truth**: All agents access knowledge through the same registry
2. **Zero Trust**: Every knowledge access is permission-checked and audit-logged
3. **Human in the Loop**: Critical decisions require human approval gates
4. **Full Observability**: Every agent decision is traceable end-to-end
5. **Pluggable**: In-memory for dev, Redis/Kafka/DB for production

## Module Architecture

```
                    ┌─────────────────────┐
                    │   ForgeAgent (base)  │
                    │  Unified API layer   │
                    └──────────┬──────────┘
                               │
          ┌────────────────────┼────────────────────┐
          │                    │                    │
          ▼                    ▼                    ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│    Registry      │  │   Permissions   │  │  Observability  │
│ ┌─────────────┐ │  │ ┌─────────────┐ │  │ ┌─────────────┐ │
│ │   Center    │ │  │ │   Policy    │ │  │ │    Trace    │ │
│ │   Source    │ │  │ │  Enforcer   │ │  │ │    Audit    │ │
│ │  Version    │ │  │ └─────────────┘ │  │ └─────────────┘ │
│ └─────────────┘ │  └─────────────────┘  └─────────────────┘
└─────────────────┘
          │                                         │
          ▼                                         ▼
┌─────────────────┐                       ┌─────────────────┐
│      Sync       │                       │    Approval     │
│ ┌─────────────┐ │                       │ ┌─────────────┐ │
│ │ Broadcaster │ │                       │ │    Node     │ │
│ │ Subscriber  │ │                       │ │  Workflow   │ │
│ └─────────────┘ │                       │ └─────────────┘ │
└─────────────────┘                       └─────────────────┘
```

## Data Flow

### Knowledge Query Flow

```
Agent.query_knowledge(tags=["product"])
    │
    ├── 1. Registry: find sources by tags
    │       └── KnowledgeSource[]
    │
    ├── 2. Enforcer: check permissions for each source
    │       ├── allowed → include in results
    │       └── denied  → log denial, exclude
    │
    ├── 3. Audit: log access attempt (allowed/denied)
    │
    ├── 4. Trace: record knowledge query step
    │
    └── 5. Return: filtered KnowledgeSource[]
```

### Knowledge Update Flow

```
Admin updates knowledge source
    │
    ├── 1. Registry: update content, bump version
    │
    ├── 2. VersionManager: record version snapshot
    │
    ├── 3. Broadcaster: publish ChangeEvent
    │       ├── Source-specific subscribers notified
    │       └── Global subscribers notified
    │
    └── 4. Subscribers: agents receive update callback
```

### Approval Flow

```
Agent needs human approval
    │
    ├── 1. Create ApprovalRequest via ApprovalNode
    │       └── Check auto-approve condition
    │
    ├── 2. If auto-approved → advance to next node
    │
    ├── 3. If pending → wait for human decision
    │       ├── Validate approver is authorized
    │       ├── Approved → advance to next node
    │       └── Rejected → workflow terminates
    │
    └── 4. All nodes approved → workflow complete
```

## Extension Points

| Component | Current (MVP) | Production |
|-----------|--------------|------------|
| Knowledge Storage | In-memory dict | PostgreSQL / MongoDB |
| Sync Transport | In-memory callbacks | Redis Pub/Sub / Kafka |
| Audit Storage | In-memory list | Elasticsearch / ClickHouse |
| Permission Backend | In-memory policy | OPA / Casbin |
| Approval UI | Programmatic API | Web Dashboard / Slack Bot |
