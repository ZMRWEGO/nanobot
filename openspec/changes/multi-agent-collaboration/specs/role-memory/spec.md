## 新增需求 (ADDED Requirements)

### 需求: 独立记忆目录
每个角色 agent 应将会话历史存储在专用记忆目录中。

#### 场景: 角色记忆路径
- **当** architect.memory_path 是 "roles/architect/"
- **当** developer.memory_path 是 "roles/developer/"
- **则** architect 会话存储在 workspace/roles/architect/memory.json
- **则** developer 会话存储在 workspace/roles/developer/memory.json

### 需求: 会话隔离
一个角色的会话历史不应包含来自其他角色的消息。

#### 场景: 隔离的 architect 记忆
- **当** architect 与 developer 协作
- **则** architect 的记忆只包含 architect 的消息和推理
- **则** architect 的记忆不包含 developer 的内部消息

#### 场景: 隔离的 developer 记忆
- **当** developer 与 architect 协作
- **则** developer 的记忆只包含 developer 的消息和推理
- **则** developer 的记忆不包含 architect 的内部消息

### 需求: 协作历史持久化
协作对话应持久化到每个参与角色的记忆中。

#### 场景: 协作后保存
- **当** 协作会话完成
- **则** 编排器将会话保存到每个角色的记忆
- **则** architect 的记忆包含其在协作中的轮次
- **则** developer 的记忆包含其在协作中的轮次

### 需求: 跨会话学习
角色 agent 应能够在处理新请求时引用过去的协作。

#### 场景: Architect 记忆保留
- **当** architect 过去设计了一个认证系统
- **当** architect 收到新请求 "为认证系统添加双因素认证"
- **则** architect 可以从其记忆中回忆起之前的设计
- **则** architect 在新响应中引用过去的决策

### 需求: 记忆目录创建
系统应创建角色记忆目录（如果不存在）。

#### 场景: 自动创建目录
- **当** 角色记忆路径不存在
- **当** 角色 agent 初始化
- **则** 系统递归创建目录
- **则** 系统在需要时创建 memory.json 文件

### 需求: 角色专用 SessionManager
每个角色 agent 应拥有自己的 SessionManager 实例，配置了其记忆路径。

#### 场景: 独立 SessionManager 实例
- **当** 多 agent 系统初始化
- **则** architect 拥有 SessionManager(workspace/roles/architect/)
- **则** developer 拥有 SessionManager(workspace/roles/developer/)
- **则** 每个 SessionManager 独立运行

### 需求: 记忆文件格式
角色记忆文件应使用与标准 nanobot 记忆文件相同的格式。

#### 场景: 标准格式
- **当** 保存角色记忆
- **则** 文件使用 JSON 格式
- **则** 结构匹配现有 memory.json 模式
- **则** 与现有 SessionManager 兼容

### 需求: 记忆合并
角色 agent 应支持记忆合并以防止无限增长。

#### 场景: 合并触发
- **当** 角色记忆超过配置的阈值
- **则** 系统运行记忆合并
- **则** 旧对话被总结
- **则** 保留总结内容
- **则** 修剪详细的旧消息

### 需求: 协作会话跟踪
每个角色的记忆应跟踪其参与的协作会话。

#### 场景: 会话元数据
- **当** 角色参与协作
- **则** 记忆记录 collaboration_id
- **则** 记忆记录其他参与角色
- **则** 记忆会话持续时间（轮次）
