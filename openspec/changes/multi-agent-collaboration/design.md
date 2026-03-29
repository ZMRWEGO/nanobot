## Context

当前 nanobot 采用单 Agent 模式：gateway 进程创建一个 `AgentLoop` 实例处理所有用户请求。消息流向是 `Channel → MessageBus → AgentLoop → LLM/Tools → MessageBus → Channel`。

对于复杂任务，单个 Agent 需要同时具备系统设计、代码实现、测试等多方面能力，这限制了处理效果。业界（如 AutoGen、AgentWire）已证明多 Agent 协作是解决此类问题的有效方案。

### 现有架构约束

- `AgentLoop` 当前设计为单例，缺少角色概念
- `MessageBus` 只支持 Channel → Agent 的单向通信
- 配置系统 (`Config`) 没有角色级别的配置结构
- Session 管理是单 Agent 模式，没有协作会话概念

## Goals / Non-Goals

**Goals:**
- 单个 gateway 进程内运行多个角色 Agent 实例
- Router Agent 动态分析请求，决定参与角色
- Agent 之间通过工具进行自主通信和协作
- 最多 40 轮协作，自动检测任务完成
- 每个角色独立的系统提示词、模型、记忆
- 协作过程对用户透明（黑盒处理）
- 协作对话持久化到角色记忆
- 向后兼容：未启用时保持原有单 Agent 行为

**Non-Goals:**
- 不支持跨进程的多 Agent 协作
- 不支持并发处理多个协作会话（排队处理）
- 不实现用户可见的协作进度（仅后台日志）
- 不区分角色的工具权限（所有角色共享所有工具）

## Decisions

### D1: 单进程多 Agent vs 多进程

**决定**: 单进程多 Agent

**理由**:
- 简化部署和管理
- 共享 MessageBus、CronService 等资源
- 避免 IPC 通信复杂度
- 内存占用可控（3-5 个角色 Agent）

**权衡**: 进程隔离性降低，一个 Agent 崩溃可能影响整体，但可以通过异常处理缓解。

### D2: Agent 实例复用 vs 每会话创建

**决定**: Agent 实例复用（角色级别单例）

**理由**:
- 减少初始化开销
- 保留跨会话的学习记忆
- 简化生命周期管理

**实现**: `MultiAgentManager` 在启动时为每个角色创建一个 `AgentLoop` 实例，所有协作会话复用这些实例。

### D3: 协作会话隔离

**决定**: 每个用户请求创建独立的 `CollaborationSession` 对象

**理由**:
- 记录协作状态（当前轮次、参与角色、对话历史）
- 隔离不同请求的协作上下文
- 支持日志记录和调试

**实现**: `CollaborationSession` 包含 session_id、current_round、conversation_history、role_contexts 等字段。

### D4: 消息路由机制

**决定**: Router Agent 动态分析

**理由**:
- 灵活适应不同类型的请求
- 避免"一刀切"的规则配置
- 可以根据请求复杂度动态调整

**实现**: Router 使用轻量级模型（如 Claude Haiku）和专用工具 `route_request`，返回 selected_roles、primary_role、task_type。

### D5: 协作控制机制

**决定**: 轮次计数 + 完成信号

**理由**:
- 简单可靠
- LLM 可以通过 `complete_task` 工具主动结束
- 40 轮上限防止无限循环

**实现**: `MultiAgentOrchestrator._run_collaboration_loop()` 每轮递增计数器，收到 `complete_task` 调用或达到上限时退出。

### D6: Agent 间通信方式

**决定**: 基于工具的同步通信

**理由**:
- 复用现有工具调用机制
- LLM 自然理解调用其他角色
- 同步模式简化逻辑（await 返回回复）

**实现**: `communicate(to_role, message)` 工具直接调用目标 Agent 的 `process_direct()`，返回回复内容。

### D7: 记忆存储策略

**决定**: 每个角色独立的记忆目录

**理由**:
- 角色可以有各自的专业积累
- 避免记忆文件过大
- 便于分析和调试

**实现**: `workspace/roles/<role_id>/memory.json`，SessionManager 使用角色专属目录。

### D8: 配置结构

**决定**: 新增 `agents.collaboration` 配置节

```yaml
agents:
  collaboration:
    enabled: true
    max_rounds: 40
    router:
      model: "anthropic/claude-haiku-4"
      system_prompt: "..."
    roles:
      architect:
        name: "架构师"
        system_prompt: "..."
        model: "anthropic/claude-opus-4"
        temperature: 0.1
        memory_path: "roles/architect/"
```

**理由**:
- 与现有 `agents.defaults` 并行
- 清晰的配置边界
- 易于扩展新角色

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        多 Agent 协作架构                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   用户请求                                                                   │
│       │                                                                     │
│       ▼                                                                     │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                    MessageBus                                       │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│       │                                                                     │
│       ▼                                                                     │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │              MultiAgentOrchestrator (新)                            │   │
│   │   - 请求队列                                                         │   │
│   │   - 调用 Router                                                      │   │
│   │   - 管理协作会话                                                     │   │
│   │   - 控制协作轮次                                                     │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│       │                              │                                     │
│       ▼                              ▼                                     │
│   ┌──────────────────┐      ┌─────────────────────────────────────┐        │
│   │  RouterAgent     │      │    MultiAgentManager (新)            │        │
│   │  (新)            │      │    ┌─────────────────────────────┐   │        │
│   │  - 分析请求      │      │    │ agents: dict[str, AgentLoop]│   │        │
│   │  - 决定角色      │      │    │                             │   │        │
│   └──────────────────┘      │    │ architect, developer, tester │   │        │
│                             │    └─────────────────────────────┘   │        │
│                             │                                     │        │
│                             │    每个 AgentLoop 有:                │        │
│                             │    - 独立的 system_prompt           │        │
│                             │    - 独立的 model                   │        │
│                             │    - 独立的 SessionManager          │        │
│                             │    - 协作工具 (communicate 等)      │        │
│                             └─────────────────────────────────────┘        │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 新增模块结构

```
nanobot/agent/multi_agent/
├── __init__.py           # 导出接口
├── manager.py            # MultiAgentManager
├── router.py             # RouterAgent
├── orchestrator.py       # MultiAgentOrchestrator
├── session.py            # CollaborationSession
├── tools.py              # CollaborationTools (communicate, broadcast, complete)
└── memory.py             # RoleMemoryManager
```

### 工具定义

```python
# Router 工具
_ROUTE_TOOL = {
    "name": "route_request",
    "description": "分析请求并决定如何处理",
    "parameters": {
        "selected_roles": ["architect", "developer", ...],
        "primary_role": "architect",
        "task_type": "design|implementation|...",
        "reasoning": "选择理由"
    }
}

# 角色协作工具
_COLLABORATION_TOOLS = [
    {
        "name": "communicate",
        "description": "与另一个角色通信",
        "parameters": {
            "to_role": "developer",
            "message": "请实现...",
            "context": {}  # 可选
        },
        "returns": "对方的回复"
    },
    {
        "name": "broadcast",
        "description": "广播给多个角色",
        "parameters": {
            "message": "...",
            "exclude_roles": []
        },
        "returns": "dict[str, str] 各角色回复"
    },
    {
        "name": "complete_task",
        "description": "标记任务完成",
        "parameters": {
            "summary": "给用户的总结",
            "artifacts": ["file1.py", ...]
        }
    }
]
```

## Risks / Trade-offs

### R1: 记忆文件膨胀

**风险**: 每个角色独立的记忆文件，长期使用后可能膨胀。

**缓解**:
- SessionManager 已有记忆合并机制
- 可以添加 `max_history_entries` 配置
- 定期清理旧对话

### R2: 协作死循环

**风险**: Agent 之间互相调用，无法收敛。

**缓解**:
- 40 轮硬上限
- `complete_task` 工具提供明确退出路径
- 可以添加"无进展检测"（如连续 5 轮消息相似）

### R3: LLM 路由不准确

**风险**: Router 选择的角色组合不合理。

**缓解**:
- Router 系统提示词包含详细的角色描述
- 可以添加"兜底规则"（如复杂任务默认包含架构师+开发者）
- 记录路由决策，便于分析优化

### R4: 资源消耗增加

**风险**: 多个 Agent 实例同时占用内存和 API 配额。

**缓解**:
- 轻量级模型（Haiku）用于 Router 和简单角色
- 可以配置"懒加载"（角色只在需要时初始化）
- 监控资源使用，添加告警

## Migration Plan

### 阶段 1: 基础设施
1. 添加配置结构 `CollaborationConfig`
2. 创建 `nanobot/agent/multi_agent/` 目录
3. 实现 `CollaborationSession` 数据结构
4. 实现 `RoleMemoryManager`

### 阶段 2: Agent 管理
1. 修改 `AgentLoop` 添加 `role_id` 和 `role_config` 参数
2. 实现 `MultiAgentManager`
3. 实现 `RouterAgent`

### 阶段 3: 协作工具
1. 实现 `CollaborationTools` 工具类
2. 实现 `communicate`、`broadcast`、`complete_task` 工具
3. 修改 AgentLoop 注册协作工具（仅在角色模式下）

### 阶段 4: 编排器
1. 实现 `MultiAgentOrchestrator`
2. 实现协作循环逻辑
3. 实现请求队列
4. 添加日志记录

### 阶段 5: Gateway 集成
1. 修改 `gateway` 命令检测模式
2. 添加多 Agent 模式启动路径
3. 保持单 Agent 模式向后兼容
4. 添加启动日志（显示启用的角色）

### 阶段 6: 测试和文档
1. 单元测试（Manager、Router、Orchestrator）
2. 集成测试（完整协作流程）
3. 配置示例文档
4. 用户使用指南

### 回滚策略

- 配置开关 `collaboration.enabled=false` 即可回到单 Agent 模式
- 代码层面不修改现有 AgentLoop 核心逻辑（只添加参数）
- 可以独立回滚（删除 multi_agent 目录，恢复 commands.py）

## Open Questions

1. **Q**: Router 是否需要记忆？
   **A**: 暂不需要。Router 是无状态的分析任务，如果发现路由模式需要优化，再考虑添加。

2. **Q**: 是否支持动态添加角色（无需重启）？
   **A**: 不支持。角色配置在启动时加载，如需修改角色需要重启 gateway。未来可以热加载。

3. **Q**: 协作失败（如超时、错误）如何处理？
   **A**: Orchestrator 捕获异常，记录日志，返回友好错误消息给用户。单个角色失败不影响其他角色。

4. **Q**: 是否支持用户干预协作过程？
   **A**: 不支持。设计为黑盒处理，如需交互，用户可以取消当前请求并发起新的。
