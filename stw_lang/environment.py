"""Runtime environment and variable scope for STW Lang 2.0."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from stw_lang.errors import STWError, UndefinedVariableError, TypeMismatchError


class Environment:
    """Stores variables, execution context, working directory, and environment settings."""

    def __init__(
        self,
        parent: Environment | None = None,
        working_directory: Path | None = None,
    ) -> None:
        self.parent = parent
        self.variables: dict[str, Any] = {}
        self.runtime = getattr(parent, "runtime", None)
        self.working_directory: Path = (
            working_directory or (parent.working_directory if parent else Path.cwd())
        ).resolve()

    def get(self, name: str, default: Any = None) -> Any:
        key = name.lower().replace(" ", "")
        if "." in key:
            parts = key.split(".")
            root_key = parts[0]
            curr = self.get(root_key)
            if curr is None:
                return default
            for part in parts[1:]:
                if isinstance(curr, dict):
                    curr = curr.get(part)
                elif hasattr(curr, part):
                    curr = getattr(curr, part)
                else:
                    return default
            return curr
        if key in self.variables:
            return self.variables[key]
        if self.parent:
            return self.parent.get(name, default)
        return default

    def set(self, name: str, value: Any) -> None:
        key = name.lower().replace(" ", "")

        # Support property path updates like profile.age
        if "." in key:
            parts = key.split(".")
            root_key = parts[0]
            target_obj = self.get(root_key)
            if target_obj is None:
                raise UndefinedVariableError(root_key)

            curr = target_obj
            for part in parts[1:-1]:
                if isinstance(curr, dict):
                    curr = curr.get(part)
                elif hasattr(curr, part):
                    curr = getattr(curr, part)
                else:
                    raise STWError(f"Cannot resolve key '{part}' in property path '{name}'")

            last_part = parts[-1]
            if isinstance(curr, dict):
                curr[last_part] = value
            elif hasattr(curr, last_part):
                setattr(curr, last_part, value)
            else:
                raise STWError(f"Cannot set property '{last_part}' on target object")
            return

        # If variable exists in parent or current, update where defined
        if key in self.variables:
            self.variables[key] = value
        elif self.parent and self.parent.has(name):
            self.parent.set(name, value)
        else:
            self.variables[key] = value

    def set_local(self, name: str, value: Any) -> None:
        key = name.lower().replace(" ", "")
        self.variables[key] = value

    def has(self, name: str) -> bool:
        key = name.lower().replace(" ", "")
        if "." in key:
            root_key = key.split(".")[0]
            return self.has(root_key)
        if key in self.variables:
            return True
        if self.parent:
            return self.parent.has(name)
        return False

    def add_to_collection(self, collection_name: str, value: Any) -> None:
        target = self.get(collection_name)
        if target is None:
            raise UndefinedVariableError(collection_name)
        if not isinstance(target, list):
            raise TypeMismatchError(f"Target '{collection_name}' is not a list")
        target.append(value)

    def remove_from_collection(self, collection_name: str, value: Any) -> None:
        target = self.get(collection_name)
        if target is None:
            raise UndefinedVariableError(collection_name)
        if not isinstance(target, list):
            raise TypeMismatchError(f"Target '{collection_name}' is not a list")
        if value in target:
            target.remove(value)

    def clear_collection(self, collection_name: str) -> None:
        target = self.get(collection_name)
        if target is None:
            raise UndefinedVariableError(collection_name)
        if isinstance(target, list):
            target.clear()
        elif isinstance(target, dict):
            target.clear()
        else:
            raise TypeMismatchError(f"Target '{collection_name}' is not clearable")

    def resolve_path(self, path_str: str) -> Path:
        path = Path(path_str).expanduser()
        if not path.is_absolute():
            path = self.working_directory / path
        return path
