## 新增需求 (ADDED Requirements)

### 需求: 路由用户请求
RouterAgent 应分析用户请求并确定哪些角色应参与协作。

#### 场景: 设计任务路由
- **当** 用户发送 "设计一个用户认证系统"
- **则** 路由器选择角色: ["architect", "developer"]
- **则** 路由器选择 primary_role: "architect"
- **则** 路由器设置 task_type: "design"

#### 场景: 实现任务路由
- **当** 用户发送 "帮我实现这个功能，代码在这里..."
- **则** 路由器选择角色: ["developer"]
- **则** 路由器选择 primary_role: "developer"
- **则** 路由器设置 task_type: "implementation"

#### 场景: 完整功能路由
- **当** 用户发送 "从零开始创建一个完整的博客系统"
- **则** 路由器选择角色: ["architect", "developer", "tester"]
- **则** 路由器选择 primary_role: "architect"
- **则** 路由器设置 task_type: "design"

### 需求: 使用轻量级模型
RouterAgent 应使用轻量级模型进行快速分析。

#### 场景: 模型选择
- **当** router.model 配置为 "anthropic/claude-haiku-4"
- **则** 路由 agent 使用 Claude Haiku 模型
- **则** 路由决策在 5 秒内完成

### 需求: 路由工具定义
RouterAgent 应有权访问 route_request 工具以输出结构化决策。

#### 场景: 工具可用性
- **当** 路由 agent 分析请求
- **则** route_request 工具可用
- **则** 工具需要: selected_roles, primary_role, task_type
- **则** 工具可选包含: reasoning

#### 场景: 工具调用
- **当** 路由器处理用户消息
- **则** 路由器调用 route_request 并传入 selected_roles 数组
- **则** 路由器调用 route_request 并传入 primary_role 字符串
- **则** 路由器返回结构化路由决策

### 需求: 处理未知请求类型
RouterAgent 应优雅地处理无法分类的请求。

#### 场景: 模糊请求
- **当** 用户发送的消息不明确映射到任何角色
- **则** 路由器默认使用通用角色（如果配置）
- **或** 路由器选择所有可用角色
- **则** 路由器提供决策理由

### 需求: 无协作工具
RouterAgent 不应拥有协作工具（communicate、broadcast、complete_task）。

#### 场景: 工具隔离
- **当** 路由 agent 初始化
- **则** 路由器不拥有 communicate 工具
- **则** 路由器不拥有 broadcast 工具
- **则** 路由器不拥有 complete_task 工具

### 需求: 角色感知
RouterAgent 应感知所有已配置的角色及其能力。

#### 场景: 动态角色发现
- **当** 配置包含角色: architect, developer, tester, pm
- **则** 路由器系统提示词包含所有 4 个角色的描述
- **则** 路由器可以选择这些角色的任何子集
- **当** 配置更改以移除 pm 角色
- **则** 路由器不再建议 pm 作为参与者
