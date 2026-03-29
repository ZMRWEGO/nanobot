"""Multi-agent manager for creating and managing role agents."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING, Any

from loguru import logger

from nanobot.agent.loop import AgentLoop
from nanobot.agent.multi_agent.memory import RoleMemoryManager
from nanobot.agent.multi_agent.router import RouterAgent
from nanobot.providers.base import GenerationSettings

if TYPE_CHECKING:
    from nanobot.bus.queue import MessageBus
    from nanobot.config.schema import Config, CollaborationConfig, CollaborationRoleConfig, ProviderConfig


class MultiAgentManager:
    """Manages multiple role Agent instances for multi-agent collaboration.

    Creates and manages:
    - Router Agent for request analysis
    - Role Agents (architect, developer, tester, etc.)
    - Shared services (MessageBus, CronService, etc.)
    """

    def __init__(
        self,
        config: Config,
        workspace: Path,
        shared_services: dict[str, Any],
    ):
        """Initialize the Multi-Agent Manager.

        Args:
            config: The full nanobot configuration
            workspace: The workspace directory
            shared_services: Dict of shared services (bus, cron, etc.)
        """
        self.config = config
        self.workspace = workspace
        self.shared = shared_services

        # Agent storage
        self.agents: dict[str, AgentLoop] = {}
        self.router_agent: RouterAgent | None = None
        self.memory_manager = RoleMemoryManager(workspace)

        # Configuration shortcuts
        self.collab_config: CollaborationConfig = config.agents.collaboration

        self._initialized = False

    def _create_llm_provider(
        self,
        provider_config: ProviderConfig,
        model: str,
        temperature: float | None = None,
    ) -> Any:
        """Create an LLMProvider instance from ProviderConfig.

        Args:
            provider_config: The ProviderConfig from schema
            model: Model name to use
            temperature: Optional temperature override

        Returns:
            An LLMProvider instance (AnthropicProvider, OpenAICompatProvider, etc.)
        """
        from nanobot.providers.registry import find_by_name

        # Determine provider name from model or use default
        provider_name = self.config.get_provider_name(model)
        spec = find_by_name(provider_name) if provider_name else None
        backend = spec.backend if spec else "openai_compat"

        # Create provider based on backend
        if backend == "openai_codex":
            from nanobot.providers.openai_codex_provider import OpenAICodexProvider
            provider = OpenAICodexProvider(default_model=model)
        elif backend == "azure_openai":
            from nanobot.providers.azure_openai_provider import AzureOpenAIProvider
            provider = AzureOpenAIProvider(
                api_key=provider_config.api_key,
                api_base=provider_config.api_base,
                default_model=model,
            )
        elif backend == "anthropic":
            from nanobot.providers.anthropic_provider import AnthropicProvider
            provider = AnthropicProvider(
                api_key=provider_config.api_key,
                api_base=provider_config.api_base or self.config.get_api_base(model),
                default_model=model,
                extra_headers=provider_config.extra_headers,
            )
        else:
            from nanobot.providers.openai_compat_provider import OpenAICompatProvider
            provider = OpenAICompatProvider(
                api_key=provider_config.api_key,
                api_base=provider_config.api_base or self.config.get_api_base(model),
                default_model=model,
                extra_headers=provider_config.extra_headers,
                spec=spec,
            )

        # Set generation settings
        defaults = self.config.agents.defaults
        provider.generation = GenerationSettings(
            temperature=temperature if temperature is not None else defaults.temperature,
            max_tokens=defaults.max_tokens,
            reasoning_effort=defaults.reasoning_effort,
        )

        return provider

    async def initialize(self) -> None:
        """Initialize all role agents and the router agent.

        This should be called once at gateway startup.
        """
        if self._initialized:
            logger.warning("MultiAgentManager already initialized")
            return

        logger.info("Initializing MultiAgentManager...")

        # Create router agent
        await self._create_router_agent()

        # Create role agents
        await self._create_role_agents()

        self._initialized = True
        logger.info(f"MultiAgentManager initialized with {len(self.agents)} role agents")

    async def _create_router_agent(self) -> None:
        """Create the Router Agent for request analysis."""
        router_cfg = self.collab_config.router

        # Get provider config for router model
        model = router_cfg.model or self.config.agents.defaults.model
        provider_config = self.config.get_provider(model)

        if not provider_config:
            raise ValueError(f"No provider found for router model: {model}")

        # Create LLMProvider instance
        provider = self._create_llm_provider(
            provider_config=provider_config,
            model=model,
            temperature=router_cfg.temperature,
        )

        # Create a minimal agent loop for routing
        from nanobot.session.manager import SessionManager

        router_agent = AgentLoop(
            bus=self.shared["bus"],
            provider=provider,
            workspace=self.workspace,
            model=model,
            max_iterations=1,  # Router only needs one turn
            session_manager=SessionManager(self.workspace),
            channels_config=self.config.channels,
            timezone=self.config.agents.defaults.timezone,
        )

        # Build role descriptions from config
        role_descriptions = self._build_role_descriptions()

        # Create RouterAgent wrapper
        self.router_agent = RouterAgent(
            agent=router_agent,
            role_descriptions=role_descriptions,
            router_system_prompt=router_cfg.system_prompt,
        )

        logger.info(f"Router agent created with model: {model}")

    def _build_role_descriptions(self) -> dict[str, str]:
        """Build role descriptions from configuration.

        Returns:
            Mapping of role_id to description string
        """
        descriptions = {}
        for role_id, role_cfg in self.collab_config.roles.items():
            parts = []
            if role_cfg.name:
                parts.append(f"{role_cfg.name}")
            if role_cfg.display_name:
                parts.append(f"({role_cfg.display_name})")
            if role_cfg.system_prompt:
                # Extract first line or first 100 chars as description
                prompt_lines = role_cfg.system_prompt.strip().split('\n')
                desc = prompt_lines[0][:100]
                parts.append(f"- {desc}")
            descriptions[role_id] = " ".join(parts)
        return descriptions

    async def _create_role_agents(self) -> None:
        """Create all configured role agents."""
        from nanobot.providers.registry import find_by_name

        # Get shared services
        bus = self.shared["bus"]
        cron = self.shared.get("cron")

        for role_id, role_cfg in self.collab_config.roles.items():
            # Determine provider config for this role
            provider_config = None
            if role_cfg.provider:
                # Use role-specific provider
                provider_spec = find_by_name(role_cfg.provider)
                if provider_spec:
                    provider_config = getattr(self.config.providers, provider_spec.name, None)
                if provider_config and not provider_config.api_key:
                    logger.warning(f"Role {role_id} provider {role_cfg.provider} has no API key, skipping")
                    provider_config = None

            # Fallback to model-based provider lookup
            if not provider_config:
                model = role_cfg.model or self.config.agents.defaults.model
                provider_config = self.config.get_provider(model)

            if not provider_config or not provider_config.api_key:
                logger.warning(f"Skipping {role_id}: no API key configured")
                continue

            # Get model name
            if role_cfg.provider:
                model = role_cfg.model or self.config.agents.defaults.model
            else:
                model = role_cfg.model or self.config.agents.defaults.model

            # Create LLMProvider instance with role-specific temperature
            provider = self._create_llm_provider(
                provider_config=provider_config,
                model=model,
                temperature=role_cfg.temperature or self.config.agents.defaults.temperature,
            )

            # Create role-specific SessionManager
            session_manager = self.memory_manager.get_session_manager(role_id, role_cfg)

            # Create the AgentLoop
            agent = AgentLoop(
                bus=bus,
                provider=provider,
                workspace=self.workspace,
                model=model,
                max_iterations=self.config.agents.defaults.max_tool_iterations,
                context_window_tokens=self.config.agents.defaults.context_window_tokens,
                web_search_config=self.config.tools.web.search,
                web_proxy=self.config.tools.web.proxy or None,
                exec_config=self.config.tools.exec,
                cron_service=cron,
                restrict_to_workspace=self.config.tools.restrict_to_workspace,
                session_manager=session_manager,
                mcp_servers=self.config.tools.mcp_servers,
                channels_config=self.config.channels,
                timezone=self.config.agents.defaults.timezone,
                role_id=role_id,
                role_config=role_cfg.model_dump(),
                system_prompt=role_cfg.system_prompt or None,
            )

            self.agents[role_id] = agent
            logger.info(f"Created role agent: {role_id} (provider={role_cfg.provider or 'auto'}, model={model})")

    def get_agent(self, role_id: str) -> AgentLoop | None:
        """Get an agent by role ID.

        Args:
            role_id: The role identifier

        Returns:
            The AgentLoop instance, or None if not found
        """
        return self.agents.get(role_id)

    def get_available_roles(self) -> list[str]:
        """Get list of available role IDs.

        Returns:
            List of role IDs
        """
        return list(self.agents.keys())

    async def shutdown(self) -> None:
        """Shutdown all agents and cleanup resources.

        This should be called during gateway shutdown.
        """
        logger.info("Shutting down MultiAgentManager...")

        # Close all role agents
        for role_id, agent in self.agents.items():
            try:
                await agent.close_mcp()
                agent.stop()
                logger.debug(f"Shut down agent: {role_id}")
            except Exception as e:
                logger.error(f"Error shutting down {role_id}: {e}")

        # Close memory manager
        self.memory_manager.close_all()

        self.agents.clear()
        self.router_agent = None
        self._initialized = False

        logger.info("MultiAgentManager shutdown complete")
