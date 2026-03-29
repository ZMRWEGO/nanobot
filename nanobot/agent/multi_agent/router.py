"""Router Agent for analyzing requests and selecting roles."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from loguru import logger

from nanobot.agent.loop import AgentLoop
from nanobot.agent.multi_agent.tools import ROUTE_TOOL


class RouterAgent:
    """Router Agent for analyzing user requests and determining participant roles.

    The Router uses a lightweight model to quickly analyze incoming requests
    and decide which role agents should participate in the collaboration.
    """

    # Timeout for router LLM calls (seconds)
    ROUTER_TIMEOUT = 30

    def __init__(
        self,
        agent: AgentLoop,
        role_descriptions: dict[str, str],
        router_system_prompt: str | None = None,
    ):
        """Initialize the Router Agent.

        Args:
            agent: The underlying AgentLoop for LLM calls
            role_descriptions: Mapping of role_id to role description
            router_system_prompt: Optional custom system prompt
        """
        self.agent = agent
        self.role_descriptions = role_descriptions
        self._system_prompt = router_system_prompt or self._default_system_prompt()

    def _default_system_prompt(self) -> str:
        """Generate the default system prompt for the router.

        Returns:
            System prompt string
        """
        role_list = "\n".join(
            f"- {role_id}: {desc}"
            for role_id, desc in self.role_descriptions.items()
        )

        return f"""你是一个智能任务路由器。你的职责是：

1. 分析用户请求的意图和需求
2. 决定需要哪些专业角色参与
3. 指定一个主导角色来协调协作

可用角色：
{role_list}

规则：
- 简单问答只需 1 个角色
- 开发任务至少需要 architect + developer
- 完整功能需要 architect + developer + tester
- 设计任务需要 designer + 可能的 architect

必须调用 route_request 工具来输出你的决策。"""

    async def analyze_request(self, user_message: str) -> dict[str, Any]:
        """Analyze a user request and determine routing.

        Args:
            user_message: The user's request message

        Returns:
            Routing decision dict with keys:
            - selected_roles: list of role IDs
            - primary_role: the primary role ID
            - task_type: the task type category
            - reasoning: explanation for the decision
        """
        logger.info(f"Router analyzing request: {user_message[:100]}...")

        # Simple keyword-based routing (faster, no LLM call)
        keywords = {
            "design": ["设计", "架构", "方案", "规划"],
            "implement": ["实现", "开发", "写代码", "编程"],
            "test": ["测试", "验证", "检查"],
            "bug": ["bug", "错误", "问题", "修复"],
        }

        selected_roles = ["architect", "developer"]  # Default
        task_type = "general"
        message_lower = user_message.lower()

        if any(kw in message_lower for kw in keywords["design"] + keywords["implement"]):
            selected_roles = ["architect", "developer", "tester"]
            task_type = "implementation"
        elif any(kw in message_lower for kw in keywords["test"]):
            selected_roles = ["tester"]
            task_type = "testing"
        elif any(kw in message_lower for kw in keywords["bug"]):
            selected_roles = ["developer", "tester"]
            task_type = "debugging"

        logger.info(
            f"Router decision (keyword-based): roles={selected_roles}, "
            f"primary=architect, type={task_type}"
        )

        return {
            "selected_roles": selected_roles,
            "primary_role": "architect",
            "task_type": task_type,
            "reasoning": "基于关键词快速匹配",
        }

    def _fallback_routing(self, user_message: str) -> dict[str, Any]:
        """Provide a fallback routing decision when analysis fails.

        Args:
            user_message: The user's request

        Returns:
            Default routing decision
        """
        # Default to architect for complex requests, or first available role
        available_roles = list(self.role_descriptions.keys())
        primary = "architect" if "architect" in available_roles else available_roles[0]

        return {
            "selected_roles": [primary],
            "primary_role": primary,
            "task_type": "general",
            "reasoning": "路由分析失败，使用默认角色",
        }

    def update_role_descriptions(self, role_descriptions: dict[str, str]) -> None:
        """Update the role descriptions known to the router.

        Args:
            role_descriptions: New mapping of role_id to description
        """
        self.role_descriptions = role_descriptions
        # Rebuild system prompt with new roles
        self._system_prompt = self._default_system_prompt()
        logger.debug(f"Router updated with roles: {list(role_descriptions.keys())}")
