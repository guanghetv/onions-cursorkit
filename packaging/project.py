"""High-level sync / check / pack orchestration."""

from __future__ import annotations

from packaging.adapters import ADAPTERS
from packaging.core import (
    AGENTS,
    display_path,
    plugin_names,
    validate_cursor_isolation,
    validate_source_lock,
    write_source_lock,
)
from packaging.skill_rules import sync_all_skill_rules, validate_all_skill_rules


def resolve_agents(agent: str | None) -> list[str]:
    if agent is None or agent in {"", "all"}:
        return list(AGENTS)
    if agent not in ADAPTERS:
        raise ValueError(f"unknown agent: {agent}; choose from {', '.join(AGENTS)}")
    return [agent]


def resolve_plugins(plugin: str | None) -> list[str]:
    names = plugin_names()
    if plugin is None or plugin in {"", "all"}:
        return names
    if plugin not in names:
        raise ValueError(f"unknown plugin: {plugin}; marketplace has: {', '.join(names)}")
    return [plugin]


def sync(*, agent: str | None = None, plugin: str | None = None) -> list[str]:
    messages: list[str] = []
    plugins = resolve_plugins(plugin)
    messages.extend(sync_all_skill_rules(plugins))
    for agent_name in resolve_agents(agent):
        adapter = ADAPTERS[agent_name]
        for plugin_name in plugins:
            target = adapter.sync(plugin_name)
            lock = write_source_lock(agent_name, plugin_name)
            messages.append(
                f"[sync] {agent_name}/{plugin_name} -> {display_path(target)} "
                f"(lock {display_path(lock)})"
            )
    return messages


def check(*, agent: str | None = None, plugin: str | None = None) -> list[str]:
    plugins = resolve_plugins(plugin)
    errors = validate_cursor_isolation()
    errors.extend(validate_all_skill_rules(plugins))
    for agent_name in resolve_agents(agent):
        adapter = ADAPTERS[agent_name]
        for plugin_name in plugins:
            errors.extend(validate_source_lock(agent_name, plugin_name))
            errors.extend(adapter.validate(plugin_name))
    return errors


def pack(
    *,
    agent: str | None = None,
    plugin: str | None = None,
    output=None,
) -> list[str]:
    messages: list[str] = []
    errors = check(agent=agent, plugin=plugin)
    if errors:
        raise RuntimeError("\n".join(errors))
    for agent_name in resolve_agents(agent):
        adapter = ADAPTERS[agent_name]
        for plugin_name in resolve_plugins(plugin):
            result = adapter.pack(plugin_name, output=output)
            messages.append(f"[pack] {agent_name}/{plugin_name} -> {display_path(result)}")
    return messages
