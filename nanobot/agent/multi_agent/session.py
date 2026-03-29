"""Collaboration session for multi-agent interactions."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class CollaborationSession:
    """A single multi-agent collaboration session.

    Tracks the state of a collaboration between multiple role agents,
    including conversation history, current round, and completion status.
    """

    # Core identification
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_message: str = ""
    sender_info: dict[str, Any] = field(default_factory=dict)

    # Router decision
    selected_roles: list[str] = field(default_factory=list)
    primary_role: str = ""
    task_type: str = ""

    # Collaboration state
    current_round: int = 0
    max_rounds: int = 40
    is_complete: bool = False

    # Conversation tracking
    conversation_history: list[dict[str, Any]] = field(default_factory=list)
    role_contexts: dict[str, dict[str, Any]] = field(default_factory=dict)

    # Completion data
    final_summary: str | None = None
    artifacts: list[str] = field(default_factory=list)

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: datetime | None = None

    def add_message(
        self,
        role: str,
        content: str,
        round_num: int | None = None,
    ) -> None:
        """Add a message to the conversation history.

        Args:
            role: The role that sent the message
            content: The message content
            round_num: The round number (defaults to current_round)
        """
        if round_num is None:
            round_num = self.current_round

        self.conversation_history.append({
            "role": role,
            "content": content,
            "round": round_num,
            "timestamp": datetime.now().isoformat(),
        })

    def get_role_context(self, role: str) -> dict[str, Any]:
        """Get the context for a specific role.

        Args:
            role: The role ID

        Returns:
            The role's context dict, or empty dict if not found
        """
        return self.role_contexts.get(role, {})

    def set_role_context(self, role: str, context: dict[str, Any]) -> None:
        """Set the context for a specific role.

        Args:
            role: The role ID
            context: The context data to store
        """
        self.role_contexts[role] = context

    def advance_round(self) -> None:
        """Advance to the next round."""
        self.current_round += 1

    def can_continue(self) -> bool:
        """Check if collaboration can continue.

        Returns:
            True if not complete and under max rounds
        """
        return not self.is_complete and self.current_round < self.max_rounds

    def complete(self, summary: str, artifacts: list[str] | None = None) -> None:
        """Mark the collaboration as complete.

        Args:
            summary: The final summary for the user
            artifacts: Optional list of generated artifacts
        """
        self.is_complete = True
        self.final_summary = summary
        if artifacts:
            self.artifacts = artifacts
        self.completed_at = datetime.now()

    def to_dict(self) -> dict[str, Any]:
        """Convert session to dictionary for logging/serialization.

        Returns:
            Dictionary representation of the session
        """
        return {
            "session_id": self.session_id,
            "user_message": self.user_message,
            "selected_roles": self.selected_roles,
            "primary_role": self.primary_role,
            "task_type": self.task_type,
            "current_round": self.current_round,
            "max_rounds": self.max_rounds,
            "is_complete": self.is_complete,
            "message_count": len(self.conversation_history),
            "final_summary": self.final_summary,
            "artifacts": self.artifacts,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
