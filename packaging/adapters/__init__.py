"""Agent-specific packaging adapters."""

from packaging.adapters.agent_plugins import AgentPluginsAdapter
from packaging.adapters.claude import ClaudeAdapter
from packaging.adapters.gemini import GeminiAdapter
from packaging.adapters.opencode import OpenCodeAdapter
from packaging.adapters.pi import PiAdapter

ADAPTERS = {
    "claude": ClaudeAdapter(),
    "pi": PiAdapter(),
    "opencode": OpenCodeAdapter(),
    "gemini": GeminiAdapter(),
    "agent-plugins": AgentPluginsAdapter(),
}

__all__ = ["ADAPTERS"]
