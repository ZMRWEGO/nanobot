"""Multi-agent orchestrator for coordinating collaboration sessions."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

from loguru import logger
from nanobot.agent.tools.base import Tool

from nanobot.agent.multi_agent.session import CollaborationSession
from nanobot.agent.multi_agent.tools import (
    handle_communicate,
    handle_broadcast,
    handle_complete_task,
    create_communicate_tool,
    create_broadcast_tool,
    create_complete_task_tool,
)

if TYPE_CHECKING:
    from nanobot.agent.loop import AgentLoop
    from nanobot.bus.events import InboundMessage, OutboundMessage
    from nanobot.bus.queue import MessageBus
    from nanobot.agent.multi_agent.manager import MultiAgentManager


class _LambdaTool(Tool):
    """Tool wrapper for async lambda functions."""

    def __init__(
        self,
        name: str,
        description: str,
        parameters: dict[str, Any],
        handler: Callable[..., Any],
    ):
        self._name = name
        self._description = description
        self._parameters = parameters
        self._handler = handler

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    @property
    def parameters(self) -> dict[str, Any]:
        return self._parameters

    async def execute(self, **kwargs: Any) -> Any:
        return await self._handler(**kwargs)


class MultiAgentOrchestrator:
    """Orchestrator for multi-agent collaboration sessions.

    Manages:
    - Request queue for sequential processing
    - Collaboration sessions (max 40 rounds)
    - Agent-to-agent communication
    - Task completion detection
    """

    def __init__(
        self,
        manager: MultiAgentManager,
        bus: MessageBus,
    ):
        """Initialize the orchestrator.

        Args:
            manager: The MultiAgentManager for accessing role agents
            bus: The MessageBus for receiving requests and sending responses
        """
        self.manager = manager
        self.bus = bus
        # Use a separate queue for orchestrator requests (not shared with agents)
        self.request_queue: asyncio.Queue[InboundMessage] = asyncio.Queue()
        self._running = False
        self._current_session: CollaborationSession | None = None
        self._main_task: asyncio.Task | None = None
        self._consumer_task: asyncio.Task | None = None
        self._bus_consumer_task: asyncio.Task | None = None

    async def run(self) -> None:
        """Start the orchestrator main loop.

        This should be called once at gateway startup.
        """
        if self._running:
            logger.warning("Orchestrator already running")
            return

        self._running = True
        logger.info("Starting MultiAgentOrchestrator...")

        # Start task to forward bus messages to our queue
        self._bus_consumer_task = asyncio.create_task(self._forward_bus_messages())

        # Start the consumer task that processes our queue
        self._consumer_task = asyncio.create_task(self._consume_requests())

        # Wait until stopped
        try:
            await asyncio.gather(self._bus_consumer_task, self._consumer_task)
        except asyncio.CancelledError:
            logger.info("Orchestrator tasks cancelled")
        finally:
            self._running = False

    async def _forward_bus_messages(self) -> None:
        """Forward messages from MessageBus to our request queue."""
        while self._running:
            try:
                msg = await self.bus.consume_inbound()
                await self.request_queue.put(msg)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error forwarding bus message: {e}")

    async def _consume_requests(self) -> None:
        """Consume requests from our queue and process them sequentially."""
        while self._running:
            try:
                # Get next request with timeout to allow checking _running
                try:
                    msg = await asyncio.wait_for(self.request_queue.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    continue

                # Process the request
                await self._process_request(msg)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in request consumer: {e}")

    async def stop(self) -> None:
        """Stop the orchestrator.

        Finishes current collaboration session before stopping.
        """
        if not self._running:
            return

        logger.info("Stopping MultiAgentOrchestrator...")
        self._running = False

        # Cancel consumer task
        if self._consumer_task:
            self._consumer_task.cancel()
            try:
                await self._consumer_task
            except asyncio.CancelledError:
                pass

        logger.info("MultiAgentOrchestrator stopped")

    async def _process_request(self, msg: InboundMessage) -> str:
        """Process a single user request through multi-agent collaboration.

        Args:
            msg: The inbound message from the user

        Returns:
            The result string to send back to the user
        """
        from nanobot.bus.events import OutboundMessage

        try:
            logger.info(f"Processing request from {msg.channel}:{msg.chat_id}")

            # Step 1: Router analyzes request
            if not self.manager.router_agent:
                error_msg = "错误: 路由 agent 未初始化"
                await self.bus.publish_outbound(OutboundMessage(
                    channel=msg.channel,
                    chat_id=msg.chat_id,
                    content=error_msg,
                ))
                return error_msg

            routing = await self.manager.router_agent.analyze_request(msg.content)

            logger.info(
                f"Routing decision: roles={routing['selected_roles']}, "
                f"primary={routing['primary_role']}"
            )

            # Step 2: Create collaboration session
            self._current_session = CollaborationSession(
                user_message=msg.content,
                sender_info={
                    "channel": msg.channel,
                    "chat_id": msg.chat_id,
                    "sender_id": msg.sender_id,
                },
                selected_roles=routing["selected_roles"],
                primary_role=routing["primary_role"],
                task_type=routing["task_type"],
                max_rounds=self.manager.collab_config.max_rounds,
            )

            # Log session start
            logger.info(
                f"[Collaboration #{self._current_session.session_id}] "
                f"Started with roles: {', '.join(routing['selected_roles'])}"
            )

            # Step 3: Run collaboration loop
            result = await self._run_collaboration_loop(self._current_session)

            # Step 4: Send result back to user
            await self.bus.publish_outbound(OutboundMessage(
                channel=msg.channel,
                chat_id=msg.chat_id,
                content=result,
            ))

            return result

        except Exception as e:
            logger.exception(f"Error processing request: {e}")
            error_msg = "处理请求时出错，请稍后重试。"
            await self.bus.publish_outbound(OutboundMessage(
                channel=msg.channel,
                chat_id=msg.chat_id,
                content=error_msg,
            ))
            return error_msg

    async def _run_collaboration_loop(self, session: CollaborationSession) -> str:
        """Run the collaboration loop for a session.

        The primary role (coordinator) decides when to call other roles via communicate() tool.

        Args:
            session: The collaboration session

        Returns:
            Final result string for the user
        """
        selected_roles = session.selected_roles
        available_role_list = selected_roles[:]
        current_role = session.primary_role

        # Track all interactions
        all_interactions: list[dict[str, str]] = []

        while session.can_continue():
            session.advance_round()

            agent = self.manager.get_agent(current_role)
            if not agent:
                logger.error(f"Agent not found for role: {current_role}")
                break

            # Log round start
            logger.info(
                f"[Collaboration #{session.session_id}] "
                f"Round {session.current_round}: {current_role}"
            )

            try:
                # Register collaboration tools
                collab_tools = self._get_collaboration_tools(available_role_list)
                registered_names = []
                for tool in collab_tools:
                    agent.tools.register(tool)
                    registered_names.append(tool.name)

                try:
                    # Build context message with previous interactions
                    context_msg = session.user_message
                    if all_interactions:
                        context_msg += "\n\n# 前序讨论\n\n"
                        for interaction in all_interactions[-5:]:  # Last 5 interactions
                            context_msg += f"## {interaction['role']}\n{interaction['content']}\n\n"

                    # Call the agent
                    response = await agent.process_direct(
                        context_msg,
                        session_key=f"collaboration:{session.session_id}:{current_role}",
                        channel=session.sender_info.get("channel", "cli"),
                        chat_id=session.sender_info.get("chat_id", "direct"),
                    )

                    content = response.content or ""
                    all_interactions.append({"role": current_role, "content": content})

                    # Log the response
                    logger.info(
                        f"[Collaboration #{session.session_id}] "
                        f"{current_role}: {(content[:150] + '...') if len(content) > 150 else content}"
                    )

                    # Check if task is complete
                    if session.is_complete:
                        logger.info(
                            f"[Collaboration #{session.session_id}] "
                            f"Task completed: {session.final_summary[:100] if session.final_summary else ''}..."
                        )
                        break

                    # Check if there's a pending communicate request
                    if hasattr(self, '_pending_communicate') and self._pending_communicate:
                        pending = self._pending_communicate
                        delattr(self, '_pending_communicate')

                        # Switch to the target role
                        current_role = pending["to_role"]
                        session.user_message = pending["message"]

                        logger.info(
                            f"[Collaboration #{session.session_id}] "
                            f"{all_interactions[-1]['role']} → {current_role}: {pending['message'][:80]}..."
                        )
                        continue

                finally:
                    for name in registered_names:
                        agent.tools.unregister(name)

            except Exception as e:
                logger.error(f"Error in collaboration round {session.current_round}: {e}")
                all_interactions.append({"role": current_role, "content": f"Error: {str(e)}"})

        # Compile final result
        if all_interactions:
            # Check if last interaction is a completion summary
            last = all_interactions[-1]["content"]
            if len(last) > 50 and any(word in last for word in ["完成", "总结", "summary", "done", "finish"]):
                return last

            # Build summary from all interactions
            summary = "\n\n---\n\n".join([
                f"## {interaction['role']}\n{interaction['content']}"
                for interaction in all_interactions
            ])
            return summary

        return "协作完成，但没有收到有效响应。"

    def _get_collaboration_tools(self, available_roles: list[str]) -> list[Tool]:
        """Get collaboration tools as Tool objects for registration.

        Args:
            available_roles: List of roles that can be communicated with

        Returns:
            List of Tool objects
        """
        tools = []

        # Communicate tool
        comm_def = create_communicate_tool(self, available_roles)
        tools.append(_LambdaTool(
            name="communicate",
            description=comm_def["function"]["description"],
            parameters=comm_def["function"]["parameters"],
            handler=lambda to_role, message, context=None: handle_communicate(
                to_role, message, context, self
            ),
        ))

        # Broadcast tool
        broadcast_def = create_broadcast_tool(self, available_roles)
        tools.append(_LambdaTool(
            name="broadcast",
            description=broadcast_def["function"]["description"],
            parameters=broadcast_def["function"]["parameters"],
            handler=lambda message, exclude_roles=None: handle_broadcast(
                message, exclude_roles, self
            ),
        ))

        # Complete task tool
        complete_def = create_complete_task_tool(self)
        tools.append(_LambdaTool(
            name="complete_task",
            description=complete_def["function"]["description"],
            parameters=complete_def["function"]["parameters"],
            handler=lambda summary, artifacts=None: handle_complete_task(
                summary, artifacts, self
            ),
        ))

        return tools

    async def _forward_to_role(
        self,
        to_role: str,
        message: str,
        context: dict[str, Any] | None = None,
    ) -> str:
        """Forward a message from one role to another.

        Args:
            to_role: The target role
            message: The message to forward
            context: Optional context data

        Returns:
            The response from the target role
        """
        agent = self.manager.get_agent(to_role)
        if not agent:
            return f"Error: 角色 {to_role} 不存在"

        if self._current_session:
            logger.info(
                f"[Collaboration #{self._current_session.session_id}] "
                f"{self._current_session.primary_role} → {to_role}"
            )

        # Build message with context
        full_message = message
        if context:
            full_message = f"[上下文: {context}]\n\n{message}"

        try:
            response = await agent.process_direct(
                full_message,
                session_key=f"collaboration:{self._current_session.session_id}:{to_role}" if self._current_session else "direct",
                channel="internal",
                chat_id=to_role,
            )

            if self._current_session:
                session = self._current_session
                session.add_message(to_role, response.content or "")

            return response.content or ""

        except Exception as e:
            logger.error(f"Error forwarding to {to_role}: {e}")
            return f"Error: {str(e)}"

    async def _broadcast_to_roles(
        self,
        message: str,
        exclude_roles: list[str] | None = None,
    ) -> dict[str, str]:
        """Broadcast a message to multiple roles.

        Args:
            message: The message to broadcast
            exclude_roles: Roles to exclude

        Returns:
            Dictionary mapping role IDs to their responses
        """
        exclude = set(exclude_roles or [])
        target_roles = [
            r for r in self._current_session.selected_roles
            if r not in exclude and r != self._current_session.primary_role
        ]

        responses = {}

        for role in target_roles:
            response = await self._forward_to_role(role, message)
            responses[role] = response

        return responses

    def _complete_collaboration(
        self,
        summary: str,
        artifacts: list[str] | None = None,
    ) -> None:
        """Mark the current collaboration as complete.

        Args:
            summary: Final summary for the user
            artifacts: Optional list of generated artifacts
        """
        if self._current_session:
            self._current_session.complete(summary, artifacts)
            logger.info(
                f"[Collaboration #{self._current_session.session_id}] "
                f"Complete: {summary[:100]}..."
            )

    async def process_direct(
        self,
        message: str,
        sender_info: dict[str, Any] | None = None,
    ) -> str:
        """Process a direct request (bypassing queue).

        This is used for testing or internal requests.

        Args:
            message: The user message
            sender_info: Optional sender information

        Returns:
            The result of the collaboration
        """
        from nanobot.bus.events import InboundMessage

        msg = InboundMessage(
            channel=sender_info.get("channel", "cli") if sender_info else "cli",
            sender_id=sender_info.get("sender_id", "system") if sender_info else "system",
            chat_id=sender_info.get("chat_id", "direct") if sender_info else "direct",
            content=message,
        )

        return await self._process_request(msg)
