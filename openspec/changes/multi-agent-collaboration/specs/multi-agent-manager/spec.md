## 新增需求 (ADDED Requirements)

### 需求: 初始化角色 Agent
MultiAgentManager 应在 gateway 启动时为每个配置的角色创建一个 AgentLoop 实例。

#### 场景: 成功初始化
- **当** gateway 启动并启用协作模式
- **当** 配置定义了角色: architect, developer, tester
- **则** 系统为 architect 创建 AgentLoop，使用其 system_prompt 和 model
- **则** 系统为 developer 创建 AgentLoop，使用其 system_prompt 和 model
- **则** 系统为 tester 创建 AgentLoop，使用其 system_prompt 和 model

#### 场景: 缺少角色配置
- **当** 某个角色被引用但未配置
- **则** 系统记录错误日志
- **则** 系统跳过该角色
- **则** 系统继续使用其他有效角色

### 需求: 创建路由 Agent
MultiAgentManager 应创建一个 RouterAgent 实例，使用路由器专用配置。

#### 场景: 路由器创建
- **当** MultiAgentManager 初始化
- **则** 系统使用配置的 router.model 创建 RouterAgent
- **则** RouterAgent 注册 route_request 工具
- **则** RouterAgent 不拥有协作工具

### 需求: 提供 Agent 访问
MultiAgentManager 应通过角色 ID 提供对角色 Agent 和路由 Agent 的访问。

#### 场景: 获取角色 Agent
- **当** 编排器请求角色 "developer" 的 agent
- **则** 系统返回 Developer AgentLoop 实例
- **则** agent 应用了 developer 的 system_prompt
- **则** agent 配置了 developer 的 model

#### 场景: 获取路由 Agent
- **当** 编排器请求路由 agent
- **则** 系统返回 RouterAgent 实例
- **则** 路由器拥有 route_request 工具

### 需求: 角色专用 Provider
MultiAgentManager 应根据每个角色的模型配置创建适当的 LLM provider。

#### 场景: 每个角色不同模型
- **当** architect.model 是 "anthropic/claude-opus-4"
- **当** developer.model 是 "openai/gpt-4"
- **当** tester.model 是 "anthropic/claude-haiku-4"
- **则** architect agent 使用 AnthropicProvider
- **则** developer agent 使用 OpenAIProvider
- **则** tester agent 使用 AnthropicProvider

### 需求: 共享服务
MultiAgentManager 应将共享服务（MessageBus、CronService）注入到每个角色 agent。

#### 场景: 共享 MessageBus
- **当** 创建多个角色 agent
- **则** 所有 agent 共享同一个 MessageBus 实例
- **则** 来自 channel 的消息对编排器可见

#### 场景: 共享 CronService
- **当** 创建角色 agent
- **则** 所有 agent 可以访问同一个 CronService
- **则** cron 任务可以在任何角色上下文中执行

### 需求: 角色记忆隔离
MultiAgentManager 应为每个角色 agent 配置独立的记忆目录。

#### 场景: 独立记忆目录
- **当** architect.memory_path 是 "roles/architect/"
- **当** developer.memory_path 是 "roles/developer/"
- **则** architect agent 将会话存储在 workspace/roles/architect/
- **则** developer agent 将会话存储在 workspace/roles/developer/
- **则** architect 的记忆不包含 developer 的对话

### 需求: Manager 生命周期
MultiAgentManager 应支持所有角色 agent 的初始化和关闭。

#### 场景: 关闭所有 Agent
- **当** gateway 正在关闭
- **则** 系统对每个角色 agent 调用 close_mcp()
- **则** 系统对每个角色 agent 调用 stop()
- **则** 系统等待所有 agent 完成清理
