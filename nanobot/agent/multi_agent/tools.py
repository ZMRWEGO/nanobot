"""Collaboration tools for multi-agent communication."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable

from loguru import logger

if TYPE_CHECKING:
    from nanobot.agent.multi_agent.orchestrator import MultiAgentOrchestrator


# Router tool definition
ROUTE_TOOL = {
    "type": "function",
    "function": {
        "name": "route_request",
        "description": "分析用户请求并决定如何处理",
        "parameters": {
            "type": "object",
            "properties": {
                "selected_roles": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "需要参与的角色",
                },
                "primary_role": {
                    "type": "string",
                    "description": "主导协作的角色",
                },
                "task_type": {
                    "type": "string",
                    "enum": ["design", "implementation", "debugging", "testing", "review", "general"],
                    "description": "任务类型分类",
                },
                "reasoning": {
                    "type": "string",
                    "description": "选择这些角色的理由",
                },
            },
            "required": ["selected_roles", "primary_role", "task_type"],
        },
    },
}


def create_communicate_tool(
    orchestrator: "MultiAgentOrchestrator",
    available_roles: list[str],
) -> dict[str, Any]:
    """Create the communicate tool for agent-to-agent communication.

    Args:
        orchestrator: The orchestrator instance to handle communication
        available_roles: List of role IDs that can be communicated with

    Returns:
        Tool definition for LLM
    """
    return {
        "type": "function",
        "function": {
            "name": "communicate",
            "description": "与另一个角色通信并获取回复",
            "parameters": {
                "type": "object",
                "properties": {
                    "to_role": {
                        "type": "string",
                        "enum": available_roles,
                        "description": f"接收消息的角色: {', '.join(available_roles)}",
                    },
                    "message": {
                        "type": "string",
                        "description": "要发送的消息内容",
                    },
                    "context": {
                        "type": "object",
                        "description": "可选的附加上下文数据",
                    },
                },
                "required": ["to_role", "message"],
            },
        },
    }


def create_broadcast_tool(
    orchestrator: "MultiAgentOrchestrator",
    available_roles: list[str],
) -> dict[str, Any]:
    """Create the broadcast tool for sending messages to multiple roles.

    Args:
        orchestrator: The orchestrator instance to handle broadcasting
        available_roles: List of role IDs that can receive broadcasts

    Returns:
        Tool definition for LLM
    """
    return {
        "type": "function",
        "function": {
            "name": "broadcast",
            "description": "广播消息给多个角色并获取所有回复",
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "要广播的消息内容",
                    },
                    "exclude_roles": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "不接收此消息的角色列表",
                        "default": [],
                    },
                },
                "required": ["message"],
            },
        },
    }


def create_complete_task_tool(
    orchestrator: "MultiAgentOrchestrator",
) -> dict[str, Any]:
    """Create the complete_task tool for signaling collaboration completion.

    Args:
        orchestrator: The orchestrator instance to handle completion

    Returns:
        Tool definition for LLM
    """
    return {
        "type": "function",
        "function": {
            "name": "complete_task",
            "description": "标记任务完成并提供最终总结给用户（调用后将结束协作）",
            "parameters": {
                "type": "object",
                "properties": {
                    "summary": {
                        "type": "string",
                        "description": "给用户的任务完成总结",
                    },
                    "artifacts": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "生成的文件列表",
                    },
                },
                "required": ["summary"],
            },
        },
    }


# Collection of all collaboration tools
COLLABORATION_TOOLS = [
    "communicate",
    "broadcast",
    "complete_task",
]


async def handle_communicate(
    to_role: str,
    message: str,
    context: dict[str, Any] | None,
    orchestrator: "MultiAgentOrchestrator",
) -> str:
    """Handle a communicate tool call.

    Instead of immediately calling the target role, this sets a pending
    communication request that the orchestrator will process in the next round.

    Args:
        to_role: The role to communicate with
        message: The message to send
        context: Optional additional context
        orchestrator: The orchestrator instance

    Returns:
        Confirmation message
    """
    try:
        logger.debug(f"Communicate: → {to_role}: {message[:100]}...")
        # Set pending communicate for the orchestrator to process
        orchestrator._pending_communicate = {
            "to_role": to_role,
            "message": message,
            "context": context,
        }
        return f"已将消息转发给 {to_role}，等待回复..."
    except Exception as e:
        logger.error(f"Error in communicate to {to_role}: {e}")
        return f"Error: 无法与 {to_role} 通信 - {str(e)}"


async def handle_broadcast(
    message: str,
    exclude_roles: list[str] | None,
    orchestrator: "MultiAgentOrchestrator",
) -> dict[str, str]:
    """Handle a broadcast tool call.

    Args:
        message: The message to broadcast
        exclude_roles: Roles to exclude from the broadcast
        orchestrator: The orchestrator instance

    Returns:
        Dictionary mapping role IDs to their responses
    """
    try:
        logger.debug(f"Broadcast: {message[:100]}... (excluding: {exclude_roles or []})")
        responses = await orchestrator._broadcast_to_roles(message, exclude_roles or [])
        return responses
    except Exception as e:
        logger.error(f"Error in broadcast: {e}")
        return {"error": f"广播失败: {str(e)}"}


def handle_complete_task(
    summary: str,
    artifacts: list[str] | None,
    orchestrator: "MultiAgentOrchestrator",
) -> str:
    """Handle a complete_task tool call.

    Args:
        summary: The final summary for the user
        artifacts: Optional list of generated artifacts
        orchestrator: The orchestrator instance

    Returns:
        Confirmation message
    """
    try:
        logger.info(f"Complete task called: {summary[:100]}...")
        orchestrator._complete_collaboration(summary, artifacts or [])
        return f"任务已完成。总结: {summary[:100]}..."
    except Exception as e:
        logger.error(f"Error in complete_task: {e}")
        return f"Error: 完成任务时出错 - {str(e)}"
