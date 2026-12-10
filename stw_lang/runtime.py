"""Runtime Engine and Global Context for STW Lang 2.0."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
import os
from pathlib import Path
import sys
from typing import Any

from stw_lang import __version__, __author__
from stw_lang.environment import Environment
from stw_lang.modules.manager import ModuleManager


class RuntimeMode(Enum):
    NORMAL = auto()
    ASSIGNMENT = auto()
    MANIPULATE_DATA = auto()


@dataclass
class RuntimeConfig:
    debug: bool = False
    interactive: bool = False
    strict_mode: bool = False
    max_loop_iterations: int = 10000
    max_recursion_depth: int = 50
    working_directory: Path = field(default_factory=Path.cwd)


class Runtime:
    """Manages language execution context, environment stack, and options."""

    _instance: Runtime | None = None

    def __init__(self, config: RuntimeConfig | None = None) -> None:
        self.config = config or RuntimeConfig()
        self.global_env = Environment(working_directory=self.config.working_directory)
        self.global_env.runtime = self
        self.current_env = self.global_env
        self.functions: dict[str, Any] = {}
        self.interpreter: Any = None
        self.selected_python = os.environ.get("STW_PYTHON_EXECUTABLE", sys.executable)
        self.active_venv: Path | None = None
        self.confirmation_handler: Any = None
        self.mode = RuntimeMode.NORMAL
        self.pending_block_lines: list[str] = []
        self.module_manager = ModuleManager()
        self.version = __version__
        self.author = __author__

    @classmethod
    def get_instance(cls) -> Runtime:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset_instance(cls, config: RuntimeConfig | None = None) -> Runtime:
        cls._instance = cls(config)
        return cls._instance

    def push_scope(self) -> Environment:
        env = Environment(parent=self.current_env, working_directory=self.current_env.working_directory)
        self.current_env = env
        return env

    def pop_scope(self) -> Environment:
        if self.current_env.parent:
            self.current_env = self.current_env.parent
        return self.current_env

    def register_function(self, name: str, func_def_node: Any) -> None:
        self.functions[name.lower()] = func_def_node

    def get_function(self, name: str) -> Any | None:
        return self.functions.get(name.lower())

    def load_module(self, module_name: str) -> Any:
        return self.module_manager.load_module(module_name, self)
