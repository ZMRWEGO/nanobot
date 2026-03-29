## Why

当前 nanobot 采用单 Agent 模式处理所有用户请求。对于复杂任务（如设计并实现一个完整功能），单个 Agent 难以在系统设计、代码实现、测试等不同领域同时保持专业性。多 Agent 协作系统可以让不同角色的 Agent 各司其职，通过自主协作完成复杂任务。

## What Changes

- **多 Agent 协作模式**: 在单个 gateway 进程内创建多个角色 Agent 实例（如架构师、开发者、测试工程师），每个角色有独立的系统提示词、模型配置和记忆
- **动态路由机制**: 新增 Router Agent 负责分析用户请求，动态决定需要哪些角色参与协作
- **协作工具集**: 新增 `communicate`、`broadcast`、`complete_task` 等工具，支持 Agent 之间自主通信和协作
- **协作编排器**: 新增 MultiAgentOrchestrator 负责管理协作会话、控制协作轮次（最多 40 轮）、协调角色切换
- **排队处理**: 用户请求进入队列，一次只处理一个协作会话，避免并发复杂度
- **角色记忆持久化**: 每个角色拥有独立的记忆文件，协作对话持久化存储，支持跨会话学习

## Capabilities

### New Capabilities
- `multi-agent-manager`: 管理多个角色 Agent 实例的生命周期和配置
- `agent-router`: 动态分析用户请求，决定参与的角色和主导角色
- `agent-orchestrator`: 编排多 Agent 协作会话，管理协作流程
- `collaboration-tools`: Agent 间通信和协作的工具集
- `role-memory`: 每个角色独立的记忆持久化

### Modified Capabilities
- `gateway`: gateway 进程支持在单 Agent 和多 Agent 模式之间切换

## Impact

- **新增模块**: `nanobot/agent/multi_agent/` 目录，包含 manager、router、orchestrator、session、tools、memory 等子模块
- **修改模块**: `nanobot/config/schema.py` 添加多 Agent 配置结构；`nanobot/cli/commands.py` 的 gateway 命令添加模式检测；`nanobot/agent/loop.py` 添加 role_id 和 role_config 参数
- **配置变更**: 新增 `agents.collaboration` 配置节，包含 enabled、max_rounds、router、roles 等配置项
- **向后兼容**: 当 `collaboration.enabled=false` 或未配置时，保持原有单 Agent 行为
- **资源消耗**: 单进程内创建多个 Agent 实例，内存占用增加；每个角色有独立的模型调用
