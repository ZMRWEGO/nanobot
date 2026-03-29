"""Multi-agent collaboration module.

This module provides functionality for running multiple AI agents with different
roles that can collaborate to complete complex tasks.
"""

from nanobot.agent.multi_agent.session import CollaborationSession
from nanobot.agent.multi_agent.manager import MultiAgentManager
from nanobot.agent.multi_agent.orchestrator import MultiAgentOrchestrator
from nanobot.agent.multi_agent.router import RouterAgent
from nanobot.agent.multi_agent.tools import (
    ROUTE_TOOL,
    COLLABORATION_TOOLS,
    create_communicate_tool,
    create_broadcast_tool,
    create_complete_task_tool,
)
from nanobot.agent.multi_agent.memory import RoleMemoryManager

__all__ = [
    "CollaborationSession",
    "MultiAgentManager",
    "MultiAgentOrchestrator",
    "RouterAgent",
    "ROUTE_TOOL",
    "COLLABORATION_TOOLS",
    "create_communicate_tool",
    "create_broadcast_tool",
    "create_complete_task_tool",
    "RoleMemoryManager",
]
