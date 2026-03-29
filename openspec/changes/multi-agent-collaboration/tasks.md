## 1. Configuration Structure

- [x] 1.1 Add `CollaborationConfig` Pydantic model to `nanobot/config/schema.py`
- [x] 1.2 Add `CollaborationRouterConfig` model
- [x] 1.3 Add `CollaborationRoleConfig` model
- [x] 1.4 Update `AgentsConfig` to include optional `collaboration: CollaborationConfig` field
- [ ] 1.5 Add validation: at least one role required when collaboration enabled
- [ ] 1.6 Write tests for configuration models

## 2. Module Structure

- [x] 2.1 Create `nanobot/agent/multi_agent/` directory
- [x] 2.2 Create `nanobot/agent/multi_agent/__init__.py` with exports
- [x] 2.3 Create `nanobot/agent/multi_agent/manager.py`
- [x] 2.4 Create `nanobot/agent/multi_agent/router.py`
- [x] 2.5 Create `nanobot/agent/multi_agent/orchestrator.py`
- [x] 2.6 Create `nanobot/agent/multi_agent/session.py`
- [x] 2.7 Create `nanobot/agent/multi_agent/tools.py`
- [x] 2.8 Create `nanobot/agent/multi_agent/memory.py`

## 3. Collaboration Session

- [x] 3.1 Implement `CollaborationSession` dataclass in `session.py`
- [x] 3.2 Add fields: session_id, user_message, selected_roles, primary_role, task_type
- [x] 3.3 Add fields: current_round, max_rounds, is_complete
- [x] 3.4 Add fields: conversation_history, role_contexts
- [x] 3.5 Add fields: final_summary, artifacts
- [x] 3.6 Implement session state management methods

## 4. Role Memory Manager

- [x] 4.1 Implement `RoleMemoryManager` class in `memory.py`
- [x] 4.2 Add method to get role-specific memory directory
- [x] 4.3 Add method to create directory if not exists
- [x] 4.4 Add method to save collaboration history to role memory
- [x] 4.5 Implement cross-session learning support
- [ ] 4.6 Write tests for memory isolation between roles

## 5. AgentLoop Modifications

- [x] 5.1 Add `role_id: str | None` parameter to `AgentLoop.__init__`
- [x] 5.2 Add `role_config: dict | None` parameter to `AgentLoop.__init__`
- [x] 5.3 Add `system_prompt: str | None` parameter to `AgentLoop.__init__`
- [ ] 5.4 Modify context building to use role-specific system_prompt
- [x] 5.5 Update SessionManager initialization with role memory path
- [ ] 5.6 Add method to check if agent is in collaboration mode
- [ ] 5.7 Write tests for role-specific configurations

## 6. Collaboration Tools

- [x] 6.1 Define `_ROUTE_TOOL` schema in `tools.py`
- [x] 6.2 Define `_COLLABORATION_TOOLS` schema (communicate, broadcast, complete_task)
- [x] 6.3 Implement `communicate` tool handler function
- [x] 6.4 Implement `broadcast` tool handler function
- [x] 6.5 Implement `complete_task` tool handler function
- [x] 6.6 Add error handling for invalid role targets
- [ ] 6.7 Add timeout handling for tool calls
- [ ] 6.8 Write tests for all collaboration tools

## 7. Router Agent

- [x] 7.1 Implement `RouterAgent` class in `router.py`
- [x] 7.2 Add method to initialize router with lightweight model
- [x] 7.3 Implement `analyze_request()` method
- [x] 7.4 Create router-specific system prompt with role descriptions
- [x] 7.5 Register only route_request tool (no collaboration tools)
- [x] 7.6 Implement handling of ambiguous/unknown request types
- [x] 7.7 Add logging for routing decisions
- [ ] 7.8 Write tests for various routing scenarios

## 8. Multi-Agent Manager

- [x] 8.1 Implement `MultiAgentManager` class in `manager.py`
- [x] 8.2 Add `__init__` accepting config, workspace, shared services
- [x] 8.3 Implement `initialize()` method
- [x] 8.4 Implement `_create_router_agent()` method
- [x] 8.5 Implement `_create_role_agent()` method for each role
- [x] 8.6 Implement `_get_provider_for_role()` method
- [x] 8.7 Add method to get agent by role_id
- [x] 8.8 Implement shutdown/cleanup methods
- [ ] 8.9 Write tests for manager initialization

## 9. Orchestrator

- [x] 9.1 Implement `MultiAgentOrchestrator` class in `orchestrator.py`
- [x] 9.2 Add `__init__` accepting MultiAgentManager and MessageBus
- [x] 9.3 Implement request queue with asyncio.Queue
- [x] 9.4 Implement `run()` method for main loop
- [x] 9.5 Implement `_consume_requests()` method
- [x] 9.6 Implement `_process_request()` method
- [x] 9.7 Implement `_run_collaboration_loop()` method
- [x] 9.8 Add round counter with max 40 limit
- [x] 9.9 Implement complete_task signal handling
- [x] 9.10 Add logging for role switches and progress
- [x] 9.11 Implement error handling and recovery
- [ ] 9.12 Write tests for orchestrator flow

## 10. Gateway Integration

- [x] 10.1 Modify `gateway` command in `nanobot/cli/commands.py`
- [x] 10.2 Add mode detection: check `config.agents.collaboration.enabled`
- [x] 10.3 Implement multi-agent startup path
- [x] 10.4 Keep single-agent path as default/fallback
- [x] 10.5 Add startup logging for detected mode
- [x] 10.6 Update shutdown handling for multi-agent mode
- [x] 10.7 Integrate heartbeat with orchestrator
- [ ] 10.8 Test backward compatibility (no collaboration config)

## 11. Configuration Examples

- [x] 11.1 Create example config with collaboration disabled (default)
- [x] 11.2 Create example config with 2 roles (architect, developer)
- [x] 11.3 Create example config with 3+ roles
- [x] 11.4 Document all configuration options
- [x] 11.5 Add comments explaining each field

## 12. Documentation

- [ ] 12.1 Write README section on multi-agent collaboration
- [ ] 12.2 Document how to configure roles
- [ ] 12.3 Document collaboration tools available to agents
- [ ] 12.4 Add troubleshooting guide
- [ ] 12.5 Document logging and debugging

## 13. End-to-End Testing

- [ ] 13.1 Test simple single-role collaboration
- [ ] 13.2 Test two-role collaboration (architect + developer)
- [ ] 13.3 Test three-role collaboration (architect + developer + tester)
- [ ] 13.4 Test max rounds limit (40 rounds)
- [ ] 13.5 Test early completion via complete_task
- [ ] 13.6 Test error handling during collaboration
- [ ] 13.7 Test memory isolation between roles
- [ ] 13.8 Test cross-session learning
- [ ] 13.9 Test backward compatibility (single agent mode)

## 14. Performance and Monitoring

- [ ] 14.1 Add metrics tracking (round count, duration per session)
- [ ] 14.2 Add monitoring for memory usage per role
- [ ] 14.3 Add logging for API calls per role
- [ ] 14.4 Test with multiple sequential requests
- [ ] 14.5 Profile and optimize hot paths

## 15. Cleanup and Polish

- [ ] 15.1 Code review all multi_agent module
- [ ] 15.2 Add type hints throughout
- [ ] 15.3 Add docstrings to all public classes/methods
- [ ] 15.4 Ensure log messages are clear and actionable
- [ ] 15.5 Final integration testing
- [ ] 15.6 Update CHANGELOG
