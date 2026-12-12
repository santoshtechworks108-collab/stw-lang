"""Command registration entry point for STW Lang 2.0."""

from __future__ import annotations

from stw_lang.commands.developer_commands import register_developer_commands
from stw_lang.commands.file_commands import register_file_commands
from stw_lang.commands.fun_commands import register_fun_commands
from stw_lang.commands.project_commands import register_project_commands
from stw_lang.commands.system_commands import register_system_commands
from stw_lang.commands.ui_commands import register_ui_commands
from stw_lang.commands.web_commands import register_web_commands
from stw_lang.commands.workflow_commands import register_workflow_commands
from stw_lang.registry import CommandRegistry


def register_all_commands(registry: CommandRegistry | None = None) -> CommandRegistry:
    if registry is None:
        registry = CommandRegistry.get_instance()
    register_file_commands(registry)
    register_system_commands(registry)
    register_web_commands(registry)
    register_developer_commands(registry)
    register_project_commands(registry)
    register_ui_commands(registry)
    register_workflow_commands(registry)
    register_fun_commands(registry)
    return registry