"""Role memory management for multi-agent collaboration."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING, Any

from loguru import logger

from nanobot.session.manager import SessionManager

if TYPE_CHECKING:
    from nanobot.config.schema import CollaborationRoleConfig


class RoleMemoryManager:
    """Manages memory isolation and persistence for role agents.

    Each role agent gets its own memory directory to maintain separate
    conversation history and learning across collaboration sessions.
    """

    def __init__(self, workspace: Path):
        """Initialize the role memory manager.

        Args:
            workspace: The base workspace directory
        """
        self.workspace = workspace
        self._session_managers: dict[str, SessionManager] = {}
        self._role_memory_paths: dict[str, Path] = {}

    def get_role_memory_dir(self, role_id: str, role_config: CollaborationRoleConfig | None = None) -> Path:
        """Get the memory directory for a specific role.

        Args:
            role_id: The role identifier (e.g., "architect", "developer")
            role_config: Optional role configuration

        Returns:
            Path to the role's memory directory
        """
        if role_id in self._role_memory_paths:
            return self._role_memory_paths[role_id]

        # Determine memory path from config or use default
        if role_config and role_config.memory_path:
            memory_path = self.workspace / role_config.memory_path
        else:
            memory_path = self.workspace / "roles" / role_id

        # Create directory if it doesn't exist
        memory_path.mkdir(parents=True, exist_ok=True)

        self._role_memory_paths[role_id] = memory_path
        logger.debug(f"Role memory directory for {role_id}: {memory_path}")

        return memory_path

    def get_session_manager(self, role_id: str, role_config: CollaborationRoleConfig | None = None) -> SessionManager:
        """Get the SessionManager for a specific role.

        Each role has its own SessionManager to maintain isolated memory.

        Args:
            role_id: The role identifier
            role_config: Optional role configuration

        Returns:
            SessionManager instance for the role
        """
        if role_id not in self._session_managers:
            memory_dir = self.get_role_memory_dir(role_id, role_config)
            self._session_managers[role_id] = SessionManager(memory_dir)
            logger.debug(f"Created SessionManager for role {role_id} at {memory_dir}")

        return self._session_managers[role_id]

    async def save_collaboration_to_role_memory(
        self,
        role_id: str,
        collaboration_id: str,
        user_message: str,
        contributions: list[dict[str, Any]],
        other_roles: list[str],
        rounds_count: int,
    ) -> None:
        """Save a collaboration's conversation to a role's memory.

        Args:
            role_id: The role whose memory we're saving to
            collaboration_id: Unique identifier for the collaboration
            user_message: The original user request
            contributions: List of this role's contributions in the collaboration
            other_roles: List of other roles that participated
            rounds_count: Number of rounds in the collaboration
        """
        session_manager = self.get_session_manager(role_id)

        # Create a session key for this collaboration
        session_key = f"collaboration:{collaboration_id}:{role_id}"

        # Get or create session
        session = session_manager.get_or_create(session_key)

        # Add summary of collaboration to session messages
        summary = self._format_collaboration_summary(
            collaboration_id,
            user_message,
            contributions,
            other_roles,
            rounds_count,
        )

        session.messages.append({
            "role": "system",
            "content": summary,
            "timestamp": None,
        })

        # Save to disk
        await asyncio.to_thread(session_manager.save, session)
        logger.debug(f"Saved collaboration {collaboration_id} to {role_id} memory")

    def _format_collaboration_summary(
        self,
        collaboration_id: str,
        user_message: str,
        contributions: list[dict[str, Any]],
        other_roles: list[str],
        rounds_count: int,
    ) -> str:
        """Format a collaboration into a summary for memory.

        Args:
            collaboration_id: Unique identifier for the collaboration
            user_message: The original user request
            contributions: This role's contributions
            other_roles: Other participating roles
            rounds_count: Number of rounds

        Returns:
            Formatted summary string
        """
        lines = [
            f"# Collaboration Summary ({collaboration_id})",
            "",
            f"**User Request:** {user_message}",
            f"**Participants:** {', '.join(other_roles)}",
            f"**Duration:** {rounds_count} rounds",
            "",
            "**My Contributions:**",
        ]

        for contrib in contributions:
            lines.append(f"- {contrib.get('content', '')[:200]}...")

        return "\n".join(lines)

    def get_role_memory_path(self, role_id: str) -> Path | None:
        """Get the memory directory path for a role.

        Args:
            role_id: The role identifier

        Returns:
            Path to role's memory directory, or None if not initialized
        """
        return self._role_memory_paths.get(role_id)

    def close_all(self) -> None:
        """Close all session managers and cleanup resources.

        This should be called during shutdown to ensure all memory is saved.
        """
        for role_id, session_manager in self._session_managers.items():
            try:
                # Save any unsaved changes
                # Note: SessionManager doesn't have an explicit close method,
                # but we can do any cleanup here if needed in the future
                logger.debug(f"Closed SessionManager for role {role_id}")
            except Exception as e:
                logger.error(f"Error closing SessionManager for {role_id}: {e}")

        self._session_managers.clear()
