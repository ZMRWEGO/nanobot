# Multi-Agent Collaboration Configuration Examples

## Overview

Multi-agent collaboration mode allows you to run multiple AI agents with different roles that work together to complete complex tasks. Each role has its own:

- **System prompt**: Defines the role's personality and expertise
- **Model**: Can use different LLM models per role
- **Memory**: Independent conversation history and learning
- **Temperature**: Different creativity levels per role

## Basic Configuration

### Disable Collaboration (Default)

```yaml
# config.yaml
agents:
  collaboration:
    enabled: false
```

### Two Roles: Architect + Developer

```yaml
# config.yaml
agents:
  collaboration:
    enabled: true
    max_rounds: 40

    router:
      model: "anthropic/claude-haiku-4"
      temperature: 0.1

    roles:
      architect:
        name: "架构师"
        display_name: "🏗️ 架构师"
        system_prompt: |
          你是一位资深的软件架构师。你的职责包括：
          - 分析需求，设计系统架构
          - 进行技术选型
          - 评估技术方案
          - 协调其他角色完成工作

          你可以使用 communicate() 工具与其他角色协作。
        model: "anthropic/claude-opus-4"
        temperature: 0.1
        memory_path: "roles/architect/"

      developer:
        name: "开发者"
        display_name: "💻 开发者"
        system_prompt: |
          你是一位全栈开发工程师。你的职责包括：
          - 编写高质量代码
          - 实现架构师设计的功能
          - 修复 bug
          - 编写测试
        model: "openai/gpt-4"
        temperature: 0.3
        memory_path: "roles/developer/"
```

### Three Roles: Full Team

```yaml
# config.yaml
agents:
  collaboration:
    enabled: true
    max_rounds: 40

    router:
      model: "anthropic/claude-haiku-4"
      temperature: 0.1

    roles:
      architect:
        name: "架构师"
        display_name: "🏗️ 架构师"
        system_prompt: |
          你是一位资深的软件架构师，擅长系统设计和技术选型。
          你负责分析需求、设计架构、协调其他角色。
        model: "anthropic/claude-opus-4"
        temperature: 0.1
        memory_path: "roles/architect/"

      developer:
        name: "开发者"
        display_name: "💻 开发者"
        system_prompt: |
          你是一位全栈开发工程师，擅长编写高质量的代码。
          你负责实现架构师设计的功能，修复 bug。
        model: "openai/gpt-4"
        temperature: 0.3
        memory_path: "roles/developer/"

      tester:
        name: "测试工程师"
        display_name: "🧪 测试工程师"
        system_prompt: |
          你是一位专业的测试工程师，擅长发现软件缺陷。
          你负责编写测试用例、执行测试、验证修复。
        model: "anthropic/claude-haiku-4"
        temperature: 0.2
        memory_path: "roles/tester/"
```

### Product Manager Role

```yaml
# config.yaml
agents:
  collaboration:
    enabled: true

    roles:
      pm:
        name: "产品经理"
        display_name: "📊 产品经理"
        system_prompt: |
          你是一位经验丰富的产品经理，擅长需求分析和产品规划。
          你负责理解用户需求、定义产品功能、制定计划。
        model: "anthropic/claude-sonnet-4"
        temperature: 0.2
        memory_path: "roles/pm/"

      designer:
        name: "设计师"
        display_name: "🎨 设计师"
        system_prompt: |
          你是一位 UI/UX 设计师，擅长用户体验设计。
          你负责设计界面、优化用户流程。
        model: "anthropic/claude-opus-4"
        temperature: 0.5
        memory_path: "roles/designer/"
```

## Configuration Fields

### Collaboration Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `enabled` | boolean | `false` | Enable multi-agent collaboration mode |
| `max_rounds` | integer | `40` | Maximum collaboration rounds before timeout |

### Router Settings

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `model` | string | `"anthropic/claude-haiku-4"` | Model for request routing (lightweight recommended) |
| `temperature` | float | `0.1` | Temperature for routing decisions |
| `system_prompt` | string | auto-generated | Optional custom system prompt for router |

### Role Settings

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | No | Display name of the role |
| `display_name` | string | No | Display name with emoji (e.g., "🏗️ 架构师") |
| `system_prompt` | string | No | Role-specific system prompt (overrides default) |
| `model` | string | No | Model to use for this role (defaults to `agents.defaults.model`) |
| `temperature` | float | No | Temperature for this role |
| `max_tokens` | integer | No | Max tokens for this role |
| `memory_path` | string | No | Path relative to workspace for role memory (e.g., `roles/architect/`) |

## Workflow

1. **User sends message** → Channel → MessageBus
2. **Router analyzes** → Selects participating roles → Picks primary role
3. **Collaboration starts** → Roles communicate via tools
4. **After max_rounds or complete_task** → Result returned to user

## Collaboration Tools

Each role agent has access to these tools:

- **`communicate(to_role, message)`**: Send message to another role
- **`broadcast(message, exclude_roles)`**: Send message to multiple roles
- **`complete_task(summary, artifacts)`**: Mark collaboration as complete

## Tips

- Use lightweight models (Haiku) for Router and simple roles
- Use capable models (Opus, GPT-4) for complex roles
- Adjust temperature per role (lower for technical, higher for creative)
- Each role learns from past collaborations via its memory
