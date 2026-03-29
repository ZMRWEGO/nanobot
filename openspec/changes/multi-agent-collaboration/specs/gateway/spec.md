## 修改需求 (MODIFIED Requirements)

### 需求: Gateway 模式选择
Gateway 命令应检测协作模式并相应初始化。

#### 场景: 单 agent 模式（默认）
- **当** gateway 启动时没有协作配置
- **或** collaboration.enabled 为 false
- **则** gateway 创建单个 AgentLoop 实例
- **则** gateway 以遗留单 agent 模式运行
- **则** 行为与预先存在的实现匹配

#### 场景: 多 agent 模式
- **当** gateway 启动时 collaboration.enabled = true
- **则** gateway 创建 MultiAgentManager
- **则** gateway 初始化所有配置的角色 agent
- **则** gateway 创建 MultiAgentOrchestrator
- **则** gateway 运行编排器而非直接 agent 循环

### 需求: 配置检测
Gateway 应从 config.agents.collaboration 读取协作配置。

#### 场景: 读取协作配置
- **当** gateway 启动
- **则** 系统检查 config.agents.collaboration
- **则** 系统读取 collaboration.enabled 布尔值
- **则** 系统读取 collaboration.max_rounds（默认 40）
- **则** 系统读取 collaboration.roles 对象

#### 场景: 缺少协作配置
- **当** config.agents.collaboration 为 None
- **则** gateway 默认为单 agent 模式
- **则** 不引发错误

### 需求: 启动日志
Gateway 应记录正在启动哪种模式以及启用了哪些角色。

#### 场景: 单 agent 模式日志
- **当** gateway 以单 agent 模式启动
- **则** 系统记录 "Starting in single-agent mode"
- **则** 系统记录模型名称

#### 场景: 多 agent 模式日志
- **当** gateway 以多 agent 模式启动
- **则** 系统记录 "Starting in multi-agent collaboration mode"
- **则** 系统记录 "Enabled roles: architect, developer, tester"
- **则** 系统记录路由器模型

### 需求: 向后兼容
Gateway 应在禁用协作时保持向后兼容。

#### 场景: 现有配置保持不变工作
- **当** 用户拥有没有协作部分的现有 config.yaml
- **当** 用户运行 `nanobot gateway`
- **则** gateway 正常以单 agent 模式启动
- **则** 所有现有功能正常工作
- **则** 行为没有破坏性更改

### 需求: Channel 集成
Gateway 应根据模式适当路由 channel 消息。

#### 场景: 单 agent 模式路由
- **当** 处于单 agent 模式
- **当** channel 通过 MessageBus 发送消息
- **则** 消息直接进入 AgentLoop
- **则** 响应发布回 channel

#### 场景: 多 agent 模式路由
- **当** 处于多 agent 模式
- **当** channel 通过 MessageBus 发送消息
- **则** 消息进入 MultiAgentOrchestrator
- **则** 编排器管理协作
- **则** 最终结果发布到 channel

### 需求: 共享服务初始化
Gateway 应在初始化 agent 之前创建共享服务。

#### 场景: 服务创建顺序
- **当** gateway 以多 agent 模式启动
- **则** 首先创建 MessageBus
- **则** 创建 CronService
- **则** 创建 ChannelManager
- **则** MultiAgentManager 接收共享服务
- **则** 所有角色 agent 共享相同的服务

### 需求: 关闭处理
Gateway 应正确关闭所有 agent 和服务。

#### 场景: 多 agent 模式关闭
- **当** gateway 在多 agent 模式下收到中断
- **则** 编排器停止消费消息
- **则** 当前协作会话完成
- **则** 所有角色 agent 停止
- **则** 所有 MCP 连接关闭
- **则** channel 停止

### 需求: 心跳集成
Gateway 应将心跳服务与活动 agent 模式集成。

#### 场景: 单 agent 模式心跳
- **当** 处于单 agent 模式
- **当** 心跳触发
- **则** 单个 AgentLoop 处理心跳任务

#### 场景: 多 agent 模式心跳
- **当** 处于多 agent 模式
- **当** 心跳触发
- **则** 编排器处理心跳任务
- **或** 主导角色 agent 处理心跳任务
