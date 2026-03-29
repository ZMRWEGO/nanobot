## 新增需求 (ADDED Requirements)

### 需求: 管理协作队列
MultiAgentOrchestrator 应维护请求队列并按顺序处理请求。

#### 场景: 队列处理
- **当** 多个用户请求同时到达
- **则** 请求按 FIFO 顺序逐个处理
- **则** 第二个请求等待第一个协作完成
- **则** 每个请求获得自己的 CollaborationSession

#### 场景: 请求消费
- **当** 编排器正在运行
- **则** 它从 MessageBus 消费消息
- **则** 它为每条消息创建 CollaborationSession
- **则** 它将会话添加到队列

### 需求: 调用路由器进行路由决策
MultiAgentOrchestrator 应调用 RouterAgent 确定每个请求的参与角色。

#### 场景: 获取路由决策
- **当** 新请求到达
- **则** 编排器使用用户消息调用路由 agent
- **则** 编排器接收包含 selected_roles 的路由决策
- **则** 编排器使用这些角色创建 CollaborationSession

### 需求: 运行协作循环
MultiAgentOrchestrator 应执行协作循环，最多 40 轮。

#### 场景: 正常协作
- **当** 协作会话启动时包含 2 个角色
- **则** 编排器首先调用主导角色 agent
- **则** 每次响应后，检查 agent 是否调用了 complete_task
- **则** 如果未完成，继续下一轮
- **则** 当调用 complete_task 时循环退出

#### 场景: 最大轮次限制
- **当** 协作达到 40 轮且未调用 complete_task
- **则** 编排器终止循环
- **则** 编排器记录 "达到最大轮次" 警告
- **则** 编排器向用户返回部分结果

#### 场景: 提前完成
- **当** agent 在第 5 轮调用 complete_task
- **则** 编排器立即终止循环
- **则** 编排器返回 complete_task 的摘要
- **则** 使用的轮次 = 5，而非 40

### 需求: 协调 Agent 通信
MultiAgentOrchestrator 应促进角色 agent 之间的通信。

#### 场景: 直接通信
- **当** architect agent 调用 communicate("developer", "实现这个")
- **则** 编排器将消息转发给 developer agent
- **则** 编排器等待 developer 的响应
- **则** 编排器将响应返回给 architect agent

#### 场景: 广播通信
- **当** agent 调用 broadcast("审查这个", exclude_roles=[])
- **则** 编排器向所有活动角色发送消息
- **则** 编排器收集所有响应
- **则** 编排器返回角色到响应的字典

### 需求: 跟踪协作状态
MultiAgentOrchestrator 应在整个协作过程中维护 CollaborationSession 状态。

#### 场景: 会话状态更新
- **当** 每轮协作执行
- **则** 编排器递增 current_round
- **则** 编排器记录哪个 agent 发言
- **则** 编排器记录消息内容
- **则** 编排器更新 session.conversation_history

### 需求: 记录协作活动
MultiAgentOrchestrator 应记录所有角色切换和 agent 通信以供调试。

#### 场景: 角色切换日志
- **当** 协作从 architect 切换到 developer
- **则** 系统记录 "[Collaboration #123] Round 3: Architect → Developer"
- **当** 协作从 developer 切换到 tester
- **则** 系统记录 "[Collaboration #123] Round 4: Developer → Tester"

#### 场景: 完成日志
- **当** agent 调用 complete_task
- **则** 系统记录 "[Collaboration #123] Complete: Architect"
- **则** 系统记录最终摘要

### 需求: 返回最终结果
MultiAgentOrchestrator 应将最终结果发布到 MessageBus 以便传递给用户。

#### 场景: 成功完成
- **当** 协作通过 complete_task 完成
- **则** 编排器发布包含摘要的 OutboundMessage
- **则** 消息发送到原始 channel 和 chat_id
- **则** 用户只收到最终摘要

#### 场景: 错误完成
- **当** 协作因异常失败
- **则** 编排器记录错误详情
- **则** 编排器发布友好的错误消息
- **则** 用户收到 "处理请求时出错，请稍后重试"

### 需求: 处理任务完成信号
MultiAgentOrchestrator 应识别并处理 complete_task 工具调用。

#### 场景: 完成任务工具调用
- **当** agent 调用 complete_task(summary="完成", artifacts=["a.py"])
- **则** 编排器接收完成信号
- **则** 编排器提取摘要和 artifacts
- **则** 编排器终止协作循环
- **则** 编排器向用户返回摘要

### 需求: 使用 Manager 初始化
MultiAgentOrchestrator 应在初始化时接受 MultiAgentManager 和 MessageBus。

#### 场景: 编排器创建
- **当** 创建编排器
- **则** 它接收 MultiAgentManager 的引用
- **则** 它接收 MessageBus 的引用
- **则** 它可以通过 manager 访问所有角色 agent
- **则** 它可以通过 bus 发布出站消息

### 需求: 生命周期管理
MultiAgentOrchestrator 应支持启动和停止操作。

#### 场景: 启动编排器
- **当** 调用 orchestrator.start()
- **则** 它开始从 bus 消费消息
- **则** 它为队列处理创建后台任务

#### 场景: 停止编排器
- **当** 调用 orchestrator.stop()
- **则** 它完成当前协作会话
- **则** 它停止消费新消息
- **则** 它等待队列清空
