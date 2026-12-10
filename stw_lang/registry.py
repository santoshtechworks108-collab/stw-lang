"""Command Registry for STW Lang 2.0."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Any

from stw_lang.errors import CommandNotFoundError, STWError


@dataclass
class CommandSpec:
    names: list[str]
    handler: Callable[..., Any]
    description: str
    example: str
    category: str = "General"
    pattern: str | None = None

    @property
    def primary_name(self) -> str:
        return self.names[0] if self.names else ""


class CommandRegistry:
    """Central registry for STW Lang commands."""

    _instance: CommandRegistry | None = None

    def __init__(self) -> None:
        self._commands: dict[str, CommandSpec] = {}
        self._specs: list[CommandSpec] = []

    @classmethod
    def get_instance(cls) -> CommandRegistry:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset_instance(cls) -> CommandRegistry:
        cls._instance = cls()
        return cls._instance

    def register(
        self,
        names: str | list[str],
        handler: Callable[..., Any],
        description: str,
        example: str,
        category: str = "General",
        pattern: str | None = None,
    ) -> CommandSpec:
        if isinstance(names, str):
            names = [names]

        spec = CommandSpec(
            names=names,
            handler=handler,
            description=description,
            example=example,
            category=category,
            pattern=pattern,
        )
        self._specs.append(spec)
        for name in names:
            self._commands[name.upper()] = spec
        return spec

    def get(self, name: str) -> CommandSpec:
        key = name.strip().upper()
        if key in self._commands:
            return self._commands[key]

        # Check partial or alias matches
        for spec in self._specs:
            for n in spec.names:
                if n.upper() == key:
                    return spec

        raise CommandNotFoundError(f"Command '{name}' is not registered.")

    def match(self, command_line: str) -> tuple[CommandSpec, dict[str, Any]] | None:
        import re

        clean_line = command_line.strip()
        if not clean_line:
            return None

        # Check regex patterns if specified on specs
        for spec in self._specs:
            if spec.pattern:
                m = re.fullmatch(spec.pattern, clean_line, flags=re.IGNORECASE | re.DOTALL)
                if m:
                    return spec, {"match": m, "groups": m.groups()}

        # Match command prefixes
        upper_line = clean_line.upper()
        # Sort specs by length of primary name descending to match longest prefix first
        sorted_specs = sorted(self._specs, key=lambda s: max(len(n) for n in s.names), reverse=True)
        for spec in sorted_specs:
            for name in spec.names:
                name_upper = name.upper()
                if upper_line == name_upper or upper_line.startswith(name_upper + " "):
                    arg_part = clean_line[len(name_upper):].strip()
                    return spec, {"raw_args": arg_part}

        return None

    def list_commands(self) -> list[CommandSpec]:
        return list(self._specs)

    def get_reference_dict(self) -> dict[str, tuple[str, str]]:
        reference = {}
        for spec in self._specs:
            key = " / ".join(spec.names)
            reference[key] = (spec.description, spec.example)
        return reference
