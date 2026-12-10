"""Command initialization and registration for STW Lang 2.0."""

from stw_lang.commands.developer_commands import register_developer_commands
from stw_lang.commands.workflow_commands import register_workflow_commands
from stw_lang.commands.file_commands import register_file_commands
from stw_lang.commands.project_commands import register_project_commands
from stw_lang.commands.system_commands import register_system_commands
from stw_lang.commands.ui_commands import register_ui_commands
from stw_lang.commands.web_commands import register_web_commands
from stw_lang.registry import CommandRegistry


def register_all_commands(registry: CommandRegistry | None = None) -> CommandRegistry:
    reg = registry or CommandRegistry.get_instance()
    register_file_commands(reg)
    register_system_commands(reg)
    register_web_commands(reg)
    register_project_commands(reg)
    register_ui_commands(reg)
    register_developer_commands(reg)
    register_workflow_commands(reg)
    return reg
