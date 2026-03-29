## 新增需求 (ADDED Requirements)

### 需求: 通信工具 (Communicate Tool)
每个角色 agent 应有权访问 communicate 工具，用于与另一个角色直接通信。

#### 场景: 成功通信
- **当** architect agent 调用 communicate(to_role="developer", message="实现登录 API")
- **则** 系统将消息转发给 developer agent
- **则** developer 在其角色上下文中处理消息
- **则** architect 收到 developer 的响应
- **则** 响应以字符串形式返回

#### 场景: 无效角色
- **当** agent 调用 communicate(to_role="nonexistent", message="...")
- **则** 系统返回错误 "Role 'nonexistent' not found"
- **则** agent 可以使用正确角色重试

#### 场景: 带上下文通信
- **当** agent 调用 communicate(to_role="tester", message="测试这个", context={"file": "auth.py"})
- **则** 上下文被传递给目标 agent
- **则** 目标 agent 可以访问上下文数据

### 需求: 广播工具 (Broadcast Tool)
每个角色 agent 应有权访问 broadcast 工具，用于同时向多个角色发送消息。

#### 场景: 广播给所有角色
- **当** architect 调用 broadcast(message="设计审查完成")
- **则** 系统向会话中的所有活动角色发送消息
- **则** 系统收集所有角色的响应
- **则** 系统返回字典 {"architect": "...", "developer": "...", "tester": "..."}

#### 场景: 带排除的广播
- **当** agent 调用 broadcast(message="...", exclude_roles=["tester"])
- **则** 系统向除 tester 外的所有角色发送消息
- **则** tester 不会收到该消息

### 需求: 完成任务工具 (Complete Task Tool)
每个角色 agent 应有权访问 complete_task 工具，用于发出协作完成信号。

#### 场景: 成功完成
- **当** architect 调用 complete_task(summary="认证系统已完成", artifacts=["auth.py", "test_auth.py"])
- **则** 协作循环终止
- **则** 摘要返回给用户
- **则** artifacts 在响应中列出

#### 场景: 无 artifacts 完成
- **当** agent 调用 complete_task(summary="完成")
- **则** 协作正常终止
- **则** artifacts 列表为空

### 需求: 工具可用性
协作工具应仅对角色 agent 可用，而不对路由 agent 或单 agent 模式可用。

#### 场景: 角色 agent 拥有工具
- **当** developer agent 处于协作模式
- **则** communicate 工具可用
- **则** broadcast 工具可用
- **则** complete_task 工具可用

#### 场景: 路由 agent 缺少工具
- **当** 路由 agent 初始化
- **则** communicate 工具不可用
- **则** broadcast 工具不可用
- **则** complete_task 工具不可用

#### 场景: 单 agent 模式缺少工具
- **当** gateway 以单 agent 模式运行（collaboration.enabled=false）
- **则** agent 不拥有 communicate 工具
- **则** agent 不拥有 broadcast 工具
- **则** agent 不拥有 complete_task 工具

### 需求: 工具描述
每个协作工具应有清晰的描述，供 LLM 理解。

#### 场景: Communicate 工具描述
- **当** LLM 考虑工具使用
- **则** communicate 描述包含: "与另一个角色通信并获取回复"
- **则** 工具显示 to_role 参数，包含可用角色的枚举

#### 场景: Complete task 描述
- **当** LLM 考虑工具使用
- **则** complete_task 描述包含: "标记任务完成并提供最终总结给用户"
- **则** 工具指示这将结束协作

### 需求: 同步执行
协作工具应同步执行，直接将结果返回给调用 agent。

#### 场景: Communicate 返回响应
- **当** agent 调用 communicate(...)
- **则** 执行阻塞，直到目标 agent 响应
- **则** agent 收到作为返回值的响应
- **则** agent 可以在后续推理中使用响应

#### 场景: Broadcast 返回所有响应
- **当** agent 调用 broadcast(...)
- **则** 执行阻塞，直到所有角色响应
- **则** agent 收到所有响应的字典
- **则** agent 可以在后续推理中迭代响应

### 需求: 错误处理
协作工具应优雅地处理错误并返回有意义的错误消息。

#### 场景: 目标 agent 错误
- **当** communicate 目标 agent 抛出异常
- **则** 工具捕获异常
- **则** 工具返回错误消息字符串
- **则** 调用 agent 可以处理错误并重试

#### 场景: 超时处理
- **当** 目标 agent 在超时时间内未响应
- **则** 工具返回超时错误
- **则** 调用 agent 可以重试或升级
